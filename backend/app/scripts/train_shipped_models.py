"""Treina os modelos PRONTOS do Predicta (offline) e os versiona no repositorio.

Substitui o retreino em memoria (sob demanda) por artefatos validados que o
serving carrega direto. Gera duas coisas:

1. BASELINE DE ANOMALIA por motor fisico (MTR-F01 / MTR-F02), treinado no dado
   REAL da Forzy (IO-Link, ``data/history_forzy_iolink.csv``). Mesma estrutura
   (``ModelBundle``) que o runtime ja consome -> vira ``artifacts/<tag>.joblib``.

2. CLASSIFICADOR DE TIPO DE FALHA, treinado no dado SINTETICO rotulado
   (``ml/data/raw/telemetry_history.csv``), usando SOMENTE features de vibracao
   + temperatura (as unicas que os motores reais possuem). Servido somente para
   o ativo de demonstracao MTR-001; nao validado para motores reais.

Uso (a partir de ``backend/``)::

    python -m app.scripts.train_shipped_models

Por padrao so o classificador sintetico e treinado/avaliado. Baselines reais
exigem --train-real-baselines --confirm-real-history-normal; nao executar sem
revisao humana do historico sem rotulos. Avaliacao e protocolo atuais estao
em app.scripts.evaluate_serving e docs/evidence/serving_evaluation.json.

Observacao de compatibilidade: o ``.joblib`` e um pickle de estimadores sklearn;
a versao de scikit-learn do container tem de casar com a do treino (ver o pin em
pyproject). Falha de desserializacao deixa o modelo indisponivel, sem treino implicito.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd


from app.modules.ml.service import (
    ARTIFACTS_DIR,
    VIBRATION_VARIABLE,
    fit_bundle,
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
REAL_CSV = BACKEND_DIR / "data" / "history_forzy_iolink.csv"
SYNTHETIC_CSV = BACKEND_DIR.parent / "ml" / "data" / "raw" / "telemetry_history.csv"

# Mapeamento Porta IO-Link -> ativo (mesmo do import_history: P1=M1=F01, P2=F02).
# (col_velocidade, col_aceleracao, col_temperatura) 0-based na linha do CSV real.
REAL_MOTORS: dict[str, tuple[int, int, int]] = {
    "MTR-F01": (3, 4, 5),
    "MTR-F02": (6, 7, 8),
}


def _rule(char: str = "-") -> str:
    return char * 68


# --------------------------------------------------------------------------- #
# 1) BASELINE DE ANOMALIA (dado real, por motor)
# --------------------------------------------------------------------------- #
def _load_real_motor(tag: str, cols: tuple[int, int, int]) -> pd.DataFrame:
    """Le o CSV IO-Link real e devolve o wide canonico de UM motor."""
    vel, accel, temp = cols
    raw = pd.read_csv(REAL_CSV, sep=";", skiprows=3, header=None, decimal=".")
    frame = pd.DataFrame(
        {
            "time": pd.to_datetime(raw[0], format="ISO8601", errors="coerce"),
            "Temperatura": pd.to_numeric(raw[temp], errors="coerce"),
            "Vibracao_Velocidade_RMS": pd.to_numeric(raw[vel], errors="coerce"),
            "Vibracao_Aceleracao_RMS": pd.to_numeric(raw[accel], errors="coerce"),
        }
    )
    frame = frame.dropna().set_index("time").sort_index()
    return frame


def train_real_baselines(*, confirmed_normal: bool = False) -> None:
    if not confirmed_normal:
        raise ValueError("Unlabelled real history requires explicit normal attestation")
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    print(_rule("="))
    print("1) BASELINE DE ANOMALIA — dado REAL Forzy (IO-Link)")
    print(_rule("="))
    for tag, cols in REAL_MOTORS.items():
        wide = _load_real_motor(tag, cols)
        available = [
            c
            for c in ("Temperatura", "Vibracao_Velocidade_RMS", "Vibracao_Aceleracao_RMS")
            if c in wide.columns
        ]
        bundle = fit_bundle(wide, available)
        out = ARTIFACTS_DIR / f"{tag}.joblib"
        joblib.dump(bundle, out)

        # Sem rotulos reais, isto e somente taxa de sinalizacao in-sample.
        # Nao comprova falso positivo nem recall e nao e avaliacao holdout.
        feats = wide[available].to_numpy(dtype=float)
        flagged = int((bundle.baseline.predict(feats) == -1).sum())
        rate = 100.0 * flagged / len(feats)
        vib = wide[VIBRATION_VARIABLE]
        print(f"\n[{tag}]  {len(wide)} amostras  |  versao {bundle.version}")
        print(f"  features: {', '.join(available)}")
        print(
            f"  vibracao real: min {vib.min():.2f}  mediana {vib.median():.2f}  "
            f"p95 {vib.quantile(0.95):.2f}  max {vib.max():.2f} mm/s"
        )
        print(f"  autoencoder: limiar de reconstrucao {bundle.anomaly_threshold:.5f}")
        print(f"  SINALIZACAO IN-SAMPLE (historico sem rotulos; nao e FPR validado): {rate:.1f}%")
        print(f"  -> salvo em {out.relative_to(BACKEND_DIR.parent)}")
    print(
        "\n  Nota: sem rotulos reais, sinalizacao nao comprova falso alarme."
        "\n  Recall (pegar falha de verdade) fica sem validacao ate haver dado"
        "\n  run-to-failure real."
    )


# --------------------------------------------------------------------------- #
# 2) CLASSIFICADOR DE TIPO DE FALHA (dado sintetico rotulado)
# --------------------------------------------------------------------------- #
def train_fault_classifier() -> dict:
    """Publish only a classifier passing independent-trajectory calibration."""
    from app.scripts.evaluate_serving import evaluate

    return evaluate(publish_classifier=True)["classifier"]


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-real-baselines", action="store_true")
    parser.add_argument("--confirm-real-history-normal", action="store_true")
    args = parser.parse_args()
    if args.train_real_baselines:
        if not args.confirm_real_history_normal:
            parser.error("Real history has no labels: explicit normal attestation is required")
        train_real_baselines(confirmed_normal=True)
    train_fault_classifier()


if __name__ == "__main__":
    main()

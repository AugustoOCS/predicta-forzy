"""Cenários reproduzíveis; exportação opcional: SPRINT4_EVIDENCE=1 pytest este arquivo."""
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import insert
from app.infra.db.timescale import telemetry_processed
from app.modules.ml.service import ml_service


async def test_three_delivery_scenarios(client, timeseries_sessionmaker):
    now = datetime.now(UTC)
    ml_service._bundles.clear()
    for tag in ("MTR-001", "MTR-F01"):
        response = await client.post("/api/v1/assets", json={"tag": tag, "name": f"Cenário {tag}"})
        assert response.status_code == 201
    async with timeseries_sessionmaker() as session:
        rows = []
        for index in range(80):
            for tag, vibration in (("MTR-001", 6.9), ("MTR-F01", 0.03)):
                for variable, value, unit in (
                    ("Vibracao_Velocidade_RMS", vibration + (index % 3)*0.001, "mm/s"),
                    ("Vibracao_Aceleracao_RMS", 2.1 if tag == "MTR-001" else 0.0, "g"),
                    ("Temperatura", 55.2 if tag == "MTR-001" else 32.0, "°C"),
                ):
                    rows.append(dict(time=now-timedelta(seconds=80-index), asset_tag=tag,
                                     variable=variable, value=value, unit=unit, quality=0))
        await session.execute(insert(telemetry_processed), rows)
        await session.commit()
    cases = [
        ("falha", {"message": "O MTR-001 apresenta falha de rolamento ou vibração elevada? O que verificar?", "asset_tag": "MTR-001"}),
        ("operacao_documentacao", {"message": "A vibração atual do motor está dentro do limite da norma ISO 10816? O que a norma recomenda?", "asset_tag": "MTR-F01"}),
        ("sem_informacao", {"message": "Qual a pressão de operação do óleo hidráulico da prensa?"}),
    ]
    results = []
    for name, request in cases:
        response = await client.post("/api/v1/rag/chat", json=request)
        assert response.status_code == 200
        body = response.json()
        if name == "sem_informacao":
            assert body["sources"] == []
            assert "informação suficiente" in body["answer"]
        else:
            assert body["sources"] and body["used_asset_context"]
            assert "Classificador de falhas" in body["answer"]
        if name == "operacao_documentacao":
            assert all(s["document_id"] != "manual-motor-mtr-001" for s in body["sources"])
        results.append({"name": name, "input": request, "http_status": response.status_code, "output": body})
    first = (await client.post("/api/v1/volt/message", json={"message": "MTR-9999"})).json()
    second = (await client.post("/api/v1/volt/message", json={"message": "MTR-9999", "state": first["state"]})).json()
    assert second["handoff"] is not None
    if os.getenv("SPRINT4_EVIDENCE") == "1":
        target = Path(__file__).resolve().parents[2] / "docs/evidence/scenarios.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"executed_at": now.isoformat(),
            "environment": "ASGI + SQLite em memória; sem LLM; telemetria de teste SIMULADA, inclusive MTR-F01; não representa nova coleta real",
            "scenarios": results, "unknown_asset": [first, second]}, ensure_ascii=False, indent=2), encoding="utf-8")

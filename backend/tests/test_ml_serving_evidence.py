"""Evidence must describe the artifact and feature path actually used by serving."""
import hashlib
import json
from pathlib import Path
from unittest.mock import AsyncMock

import numpy as np
import pandas as pd

from app.modules.ml import service as serving
from app.scripts.train_shipped_models import REAL_MOTORS, _load_real_motor, train_real_baselines


def test_unlabelled_real_training_requires_attestation():
    import pytest
    with pytest.raises(ValueError, match='attestation'):
        train_real_baselines()


def test_evidence_matches_shipped_artifacts():
    root = Path(__file__).resolve().parents[2]
    evidence = json.loads((root / 'docs/evidence/serving_evaluation.json').read_text(encoding='utf-8'))
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    assert evidence['classifier']['served_artifact_sha256'] == digest(serving.FAULT_CLASSIFIER_PATH)
    for tag in REAL_MOTORS:
        assert evidence['real_shipped_bundles']['assets'][tag]['artifact_sha256'] == digest(
            serving.ARTIFACTS_DIR / f'{tag}.joblib')
    classifier = serving.MlService()._load_fault_classifier()
    assert classifier['provenance']['train_sha256'] != classifier['provenance']['test_sha256']
    assert set(classifier['classes']) == {'normal', 'overload', 'spike', 'unbalance', 'bearing_wear'}


async def test_fault_prediction_uses_evaluated_artifact_and_features():
    runtime = serving.MlService()
    artifact = runtime._load_fault_classifier()
    rng = np.random.default_rng(17)
    wide = pd.DataFrame({
        'Vibracao_Velocidade_RMS': rng.normal(2., .2, 45),
        'Vibracao_Aceleracao_RMS': rng.normal(.3, .02, 45),
        'Temperatura': rng.normal(50., 2., 45),
    })
    runtime._fetch_wide = AsyncMock(return_value=wide.tail(30))
    response = await runtime.predict_fault(None, 'MTR-001')
    features = serving.build_fault_features(wide.iloc[:, 0], wide.iloc[:, 1], wide.iloc[:, 2])
    latest = features[artifact['features']].to_numpy(float)[-1:]
    assert response.available is True
    assert response.fault == artifact['model'].predict(latest)[0]
    assert response.confidence == round(float(artifact['model'].predict_proba(latest).max()), 3)
    assert (await runtime.predict_fault(None, 'MTR-F01')).available is False


async def test_real_bundle_predictions_match_historical_replay():
    for tag, cols in REAL_MOTORS.items():
        runtime = serving.MlService()
        assert runtime._load_shipped(tag)
        bundle = runtime._bundles[tag]
        wide = _load_real_motor(tag, cols).tail(30)
        runtime._fetch_wide = AsyncMock(return_value=wide)
        baseline = await runtime.predict_baseline(None, tag, train_if_missing=False)
        latest = wide[list(bundle.features)].to_numpy(float)[-1:]
        assert baseline.score == round(float(bundle.baseline.score_samples(latest)[0]), 4)
        expected = 'normal' if bundle.baseline.predict(latest)[0] == 1 else 'anomalo'
        assert baseline.decision == expected
        anomaly = await runtime.predict_anomaly(None, tag, train_if_missing=False)
        window = wide[serving.VIBRATION_VARIABLE].to_numpy(float)[-serving.WINDOW_SIZE:].reshape(1, -1)
        error = float(np.mean((window - bundle.autoencoder.predict(window))**2))
        assert anomaly.reconstruction_error == round(error, 5)
        assert anomaly.is_anomaly == (error > bundle.anomaly_threshold)

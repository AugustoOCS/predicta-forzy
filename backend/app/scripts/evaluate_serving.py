"""Reproduce serving evaluation; --publish-classifier replaces only demo classifier.
From backend: ../.venv/Scripts/python.exe -m app.scripts.evaluate_serving --publish-classifier
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import platform
import warnings
from datetime import UTC, datetime
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import classification_report, confusion_matrix, f1_score, roc_auc_score
from app.modules.ml import service as serving
from app.scripts.train_shipped_models import REAL_CSV, REAL_MOTORS, _load_real_motor

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / 'docs/evidence/serving_evaluation.json'
CLASSES = ['bearing_wear', 'normal', 'overload', 'spike', 'unbalance']
RENAME = dict(zip(['voltage_v', 'current_a', 'temperature_c', 'rotation_rpm',
    'vibration_velocity_rms', 'vibration_acceleration_rms'], serving.SENSOR_ORDER))
CALIBRATION_MIN_MACRO_F1 = .85  # fixed before examining test; no test tuning


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def trajectories():
    path = ROOT / 'edge/data_generator/generate_dataset.py'
    spec = importlib.util.spec_from_file_location('evaluation_generator', path)
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    datasets, provenance = {}, {}
    for name, seed, month in [('train', 42, 1), ('calibration', 43, 5), ('test', 44, 9)]:
        path = ROOT / f'ml/data/synthetic/serving_evaluation/{name}_seed{seed}.csv'
        generator.generate(path, seed=seed, start=datetime(2025, month, 1, tzinfo=UTC))
        frame = pd.read_csv(path, parse_dates=['time'])
        datasets[name] = frame
        provenance[name] = {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path),
            'rows': len(frame), 'seed': seed, 'start': frame.time.iloc[0].isoformat(),
            'end': frame.time.iloc[-1].isoformat(),
            'class_counts': {str(k): int(v) for k,v in frame.label.value_counts().items()}}
    return datasets, provenance


def fault_features(frame):
    return serving.build_fault_features(frame.vibration_velocity_rms,
        frame.vibration_acceleration_rms, frame.temperature_c)


def fault_report(model, x, labels):
    pred = model.predict(x)
    return {'n_test': len(labels), 'macro_f1': float(f1_score(labels, pred, average='macro')),
        'report': classification_report(labels, pred, labels=CLASSES, output_dict=True, zero_division=0),
        'confusion_matrix': confusion_matrix(labels, pred, labels=CLASSES).tolist(), 'class_order': CLASSES}


def binary_report(y, pred, score):
    y, pred = np.asarray(y, dtype=int), np.asarray(pred, dtype=int)
    report = classification_report(y, pred, output_dict=True, zero_division=0)
    return {'n_test': len(y), 'precision': report['1']['precision'], 'recall': report['1']['recall'],
        'f1': report['1']['f1-score'], 'roc_auc': float(roc_auc_score(y, score)),
        'fpr_normal': float(pred[y == 0].mean()),
        'confusion_matrix': confusion_matrix(y, pred, labels=[0,1]).tolist()}


def longest_normal_run(frame, max_rows=833):
    """Choose one contiguous normal interval, never join separated runs."""
    mask = frame.label.eq('normal')
    groups = mask.ne(mask.shift()).cumsum()
    runs = [part for _,part in frame[mask].groupby(groups[mask])]
    selected = max(runs, key=len).iloc[:max_rows].copy()
    if len(selected) < serving.MIN_TRAINING_SAMPLES + serving.WINDOW_SIZE:
        raise ValueError('No sufficiently long normal interval')
    return selected


def evaluate_fit_bundle(frame):
    normal = longest_normal_run(frame.iloc[:int(len(frame)*.5)])
    wide = normal.rename(columns=RENAME).set_index('time')
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always', ConvergenceWarning)
        bundle = serving.fit_bundle(wide, list(serving.SENSOR_ORDER))
    test = frame.iloc[int(len(frame)*.65)+64:].reset_index(drop=True)
    x = test.rename(columns=RENAME)[list(bundle.features)].to_numpy(float)
    baseline = binary_report(test.label.ne('normal'), bundle.baseline.predict(x) == -1,
                             -bundle.baseline.score_samples(x))
    windows = serving._make_windows(test.vibration_velocity_rms.to_numpy(float), serving.WINDOW_SIZE)
    normal_windows = np.lib.stride_tricks.sliding_window_view(
        test.label.eq('normal').to_numpy(), serving.WINDOW_SIZE).all(axis=1)
    error = np.mean((windows - bundle.autoencoder.predict(windows))**2, axis=1)
    anomaly = binary_report(~normal_windows, error > bundle.anomaly_threshold, error)
    return {'implementation': 'app.modules.ml.service.fit_bundle', 'code_sha256': sha(Path(serving.__file__)),
        'model_kind': 'fresh runtime-equivalent fit, not shipped artifact', 'features': list(bundle.features),
        'baseline_n_estimators': bundle.baseline.n_estimators, 'ae_window': serving.WINDOW_SIZE,
        'ae_hidden_layers': list(bundle.autoencoder.hidden_layer_sizes), 'training_rows': len(normal),
        'training_start': normal.time.iloc[0].isoformat(), 'training_end': normal.time.iloc[-1].isoformat(),
        'test_start': test.time.iloc[0].isoformat(), 'test_end': test.time.iloc[-1].isoformat(),
        'normal_selection': 'longest contiguous labelled-normal interval in first50%, capped833 rows',
        'threshold_policy': 'exact runtime P99 on training windows (in-sample, not recalibrated)',
        'ae_threshold': bundle.anomaly_threshold, 'warnings': [str(w.message) for w in captured],
        'baseline': baseline, 'anomaly': anomaly}


def evaluate_real():
    result = {'dataset': {'path': REAL_CSV.relative_to(ROOT).as_posix(), 'sha256': sha(REAL_CSV),
                          'labels': 'absent'}, 'assets': {}}
    for tag,cols in REAL_MOTORS.items():
        loader = serving.MlService()
        if not loader._load_shipped(tag):
            raise RuntimeError(f'Serving loader failed: {tag}')
        bundle = loader._bundles[tag]
        wide = _load_real_motor(tag, cols)
        pred = bundle.baseline.predict(wide[list(bundle.features)].to_numpy(float)) == -1
        windows = serving._make_windows(wide[serving.VIBRATION_VARIABLE].to_numpy(float), serving.WINDOW_SIZE)
        error = np.mean((windows - bundle.autoencoder.predict(windows))**2, axis=1)
        result['assets'][tag] = {'artifact_sha256': sha(serving.ARTIFACTS_DIR / f'{tag}.joblib'),
            'artifact_version': bundle.version, 'features': list(bundle.features), 'rows': len(wide),
            'start': wide.index[0].isoformat(), 'end': wide.index[-1].isoformat(),
            'baseline_flagged': int(pred.sum()), 'baseline_flag_rate': float(pred.mean()),
            'ae_windows': len(windows), 'ae_flagged': int((error > bundle.anomaly_threshold).sum()),
            'ae_flag_rate': float((error > bundle.anomaly_threshold).mean()),
            'ae_threshold': bundle.anomaly_threshold,
            'interpretation': 'unlabelled historical replay, possibly training data; NOT FPR, recall or holdout'}
    return result


def evaluate(publish_classifier=False, output=OUTPUT):
    data, provenance = trajectories()
    old_hash = sha(serving.FAULT_CLASSIFIER_PATH)
    old = serving.MlService()._load_fault_classifier()
    if old is None:
        raise RuntimeError('Current classifier failed serving loader')
    result = {'schema_version': 1,
        'command': 'python -m app.scripts.evaluate_serving' + (' --publish-classifier' if publish_classifier else ''),
        'versions': {'python': platform.python_version(), 'sklearn': sklearn.__version__,
                     'numpy': np.__version__, 'pandas': pd.__version__},
        'code_hashes': {name: sha(ROOT/name) for name in ['backend/app/modules/ml/service.py',
            'backend/app/scripts/evaluate_serving.py', 'edge/data_generator/generate_dataset.py',
            'edge/opcua_simulator/models.py', 'edge/opcua_simulator/fault_injection.py']},
        'datasets': provenance, 'runtime_fit_bundle': evaluate_fit_bundle(data['train']),
        'real_shipped_bundles': evaluate_real()}
    features = {name: fault_features(frame) for name,frame in data.items()}
    candidate = RandomForestClassifier(n_estimators=80, max_depth=16,
        class_weight='balanced_subsample', random_state=42, n_jobs=1)
    candidate.fit(features['train'].to_numpy(float), data['train'].label)
    calibration = fault_report(candidate, features['calibration'].to_numpy(float), data['calibration'].label)
    accepted = calibration['macro_f1'] >= CALIBRATION_MIN_MACRO_F1 and list(candidate.classes_) == CLASSES
    # Selection is frozen here; test cannot influence this decision.
    test = fault_report(candidate, features['test'].to_numpy(float), data['test'].label)
    old_replay = fault_report(old['model'], features['train'][old['features']].to_numpy(float), data['train'].label)
    old_test = fault_report(old['model'], features['test'][old['features']].to_numpy(float), data['test'].label)
    protocol = {'protocol': 'independent complete trajectories train42 / calibration43 / test44; no shared windows',
        'train_sha256': provenance['train']['sha256'], 'calibration_sha256': provenance['calibration']['sha256'],
        'test_sha256': provenance['test']['sha256'], 'synthetic_only': True,
        'calibration_min_macro_f1': CALIBRATION_MIN_MACRO_F1}
    published = publish_classifier and accepted
    if published:
        joblib.dump({'model': candidate, 'features': list(features['train'].columns),
            'classes': list(candidate.classes_), 'provenance': protocol}, serving.FAULT_CLASSIFIER_PATH)
        reloaded = serving.MlService()._load_fault_classifier()
        if reloaded is None:
            raise RuntimeError('Published model failed serving loader')
        np.testing.assert_array_equal(candidate.predict(features['test'].to_numpy(float)),
            reloaded['model'].predict(features['test'].to_numpy(float)))
        (serving.ARTIFACTS_DIR/'fault_classifier_metrics.json').write_text(json.dumps(
            dict(test, protocol=protocol, artifact_sha256=sha(serving.FAULT_CLASSIFIER_PATH)),
            indent=2, allow_nan=False)+'\n', encoding='utf-8')
    result['classifier'] = {'previous_artifact_sha256': old_hash,
        'previous_train42_replay': old_replay,
        'previous_train42_replay_interpretation': 'may overlap original training; descriptive replay, NOT holdout',
        'previous_seed44_test': old_test, 'candidate_protocol': protocol,
        'candidate_calibration': calibration, 'candidate_test': test,
        'calibration_accepted': accepted, 'published': published,
        'served_artifact_sha256': sha(serving.FAULT_CLASSIFIER_PATH),
        'served_seed44_test': test if published else old_test,
        'served_provenance': protocol if published else old.get('provenance', 'legacy unknown'),
        'limitations': ['Independent noise realizations of SAME physics/fault schedule, not independent real machines.',
            'Spikes in voltage/current/rotation may be invisible to vibration/temperature-only features.',
            'No real-fault ground truth, probability calibration or RUL validation.',
            'Overlapping test windows are correlated; no IID confidence intervals claimed.']}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'output': str(output), 'published': published,
        'served_macro_f1': result['classifier']['served_seed44_test']['macro_f1'],
        'served_hash': result['classifier']['served_artifact_sha256']}, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish-classifier', action='store_true')
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    evaluate(args.publish_classifier, args.output)

if __name__ == '__main__':
    main()

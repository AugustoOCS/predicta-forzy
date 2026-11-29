"""Temporal evaluation adapted from avaliar_modelos.py; never fits on the test set.

Run from any directory. Only training rows are sampled; all holdout rows are scored.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import sklearn
from features import DATA_PATH, build_features, load_dataset
from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.neural_network import MLPRegressor

WINDOW = 32
PURGE = 64
CLASSES = ('overload', 'unbalance', 'spike', 'bearing_wear')
DEFAULT_OUTPUT = Path(__file__).resolve().parents[2] / 'docs/evidence/model_evaluation.json'


def split_frames(frame):
    """Chronological 50/15/35 split, with a 64-reading gap at each boundary."""
    a, b = int(len(frame) * .50), int(len(frame) * .65)
    if a < 128 or b - a < 128 or len(frame) - b < 128:
        raise ValueError('Dataset too short for temporal evaluation')
    return [part.reset_index(drop=True) for part in
            (frame.iloc[:a], frame.iloc[a + PURGE:b], frame.iloc[b + PURGE:])]


def windows(frame):
    values = frame.vibration_velocity_rms.to_numpy(float)
    x = np.lib.stride_tricks.sliding_window_view(values, WINDOW).copy()
    normal = np.lib.stride_tricks.sliding_window_view(
        (frame.label == 'normal').to_numpy(), WINDOW).all(axis=1)
    return x, normal


def metrics(y, pred, score, labels):
    normal = y == 0
    return {
        'n_test': len(y), 'precision': precision_score(y, pred, zero_division=0),
        'recall': recall_score(y, pred, zero_division=0),
        'f1': f1_score(y, pred, zero_division=0),
        'roc_auc': roc_auc_score(y, score) if len(np.unique(y)) == 2 else None,
        'fpr_normal': float(pred[normal].mean()) if normal.any() else None,
        'recall_by_endpoint_class': {
            c: {'support': int((labels == c).sum()),
                'recall': float(pred[labels == c].mean()) if (labels == c).any() else None}
            for c in CLASSES},
    }


def evaluate(path: Path, max_train: int = 20000, seed: int = 42):
    if max_train < 100:
        raise ValueError('max_train must be at least 100')
    frame = load_dataset(path)
    if frame.time.duplicated().any() or frame.asset_tag.nunique() != 1:
        raise ValueError('Expected one asset with unique timestamps')
    if not frame.time.diff().dropna().eq(frame.time.diff().dropna().iloc[0]).all():
        raise ValueError('Expected regularly sampled telemetry (no gaps)')
    train, calibration, test = split_frames(frame)
    rng = np.random.default_rng(seed)

    def sample(x):
        return x[rng.choice(len(x), max_train, replace=False)] if len(x) > max_train else x

    # Build causal features before selecting normal rows, preserving temporal adjacency.
    features = build_features(train).to_numpy(float)
    normal_context = (train.label == 'normal').rolling(PURGE + 1).sum().eq(PURGE + 1)
    x = sample(features[normal_context])
    baseline = IsolationForest(n_estimators=200, contamination=.03, random_state=seed)
    baseline.fit(x)
    test_features = build_features(test).to_numpy(float)[PURGE:]
    labels = test.label.to_numpy()[PURGE:]
    result = {'baseline': metrics((labels != 'normal').astype(int),
        (baseline.predict(test_features) == -1).astype(int),
        -baseline.score_samples(test_features), labels)}
    result['baseline']['n_train'] = len(x)
    tx, tn = windows(train)
    cx, cn = windows(calibration)
    vx, vn = windows(test)
    tx = sample(tx[tn])
    if not len(tx) or not cn.any():
        raise ValueError('Normal training/calibration windows required')
    ae = MLPRegressor(hidden_layer_sizes=(16, 6, 16), max_iter=600, random_state=seed)
    ae.fit(tx, tx)
    threshold = float(np.percentile(np.mean((cx[cn] - ae.predict(cx[cn])) ** 2, axis=1), 99))
    error = np.mean((vx - ae.predict(vx)) ** 2, axis=1)
    result['anomaly'] = metrics((~vn).astype(int), (error > threshold).astype(int), error,
                                test.label.to_numpy()[WINDOW - 1:])
    result['anomaly'].update(threshold_p99_calibration=threshold, n_train=len(tx),
                             n_calibration_normal=int(cn.sum()), n_iterations=int(ae.n_iter_))
    result['protocol'] = {
        'source_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'source_name': path.name, 'n_rows': len(frame), 'seed': seed, 'max_train': max_train,
        'split': 'chronological 50% train / 15% calibration / 35% test; purge 64 rows',
        'partitions': [{ 'rows': len(p), 'start': p.time.iloc[0].isoformat(),
                       'end': p.time.iloc[-1].isoformat(),
                       'class_counts': {str(k): int(v) for k,v in p.label.value_counts().items()}}
                       for p in (train, calibration, test)],
        'versions': {'python': platform.python_version(), 'sklearn': sklearn.__version__,
                     'numpy': np.__version__},
        'limitations': [
            'Synthetic single motor trajectory; not evidence of real-world fault recall.',
            'Absent test classes have null recall; future bearing wear is intentionally unseen.',
            'Anomaly target is any non-normal reading in window; per-class recall uses endpoint label.',
            'Offline 20-feature baseline and window-32 AE differ from serving models.',
            'RUL and shipped fault classifier are not evaluated by this command.',
        ],
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DATA_PATH)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument('--max-train', type=int, default=20000)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    result = evaluate(args.data, args.max_train, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()

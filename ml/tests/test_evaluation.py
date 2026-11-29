"""Regression checks for temporal leakage and metric reporting."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pipelines'))
from avaliar_modelos import PURGE, metrics, split_frames, windows


def test_temporal_partitions_are_disjoint_and_purged():
    frame = pd.DataFrame({'row': np.arange(1000)})
    train, calibration, test = split_frames(frame)
    assert calibration.row.min() - train.row.max() == PURGE + 1
    assert test.row.min() - calibration.row.max() == PURGE + 1
    assert set(train.row).isdisjoint(test.row)


def test_normal_windows_never_join_across_faults():
    labels = np.full(100, 'normal', dtype=object)
    labels[50] = 'spike'
    frame = pd.DataFrame({'vibration_velocity_rms': np.arange(100), 'label': labels})
    x, normal = windows(frame)
    assert not any(50 in row for row in x[normal])
    assert all(np.diff(row).tolist() == [1] * 31 for row in x)


def test_absent_test_class_is_null_not_perfect_recall():
    report = metrics(np.array([0, 1]), np.array([0, 1]), np.array([.1, .9]),
                     np.array(['normal', 'spike']))
    assert report['recall_by_endpoint_class']['unbalance'] == {'support': 0, 'recall': None}
    assert report['recall_by_endpoint_class']['spike']['recall'] == 1.0

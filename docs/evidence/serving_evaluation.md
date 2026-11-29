# Serving: evidence tied to code and artifacts

Primary evidence: `serving_evaluation.json`. This evaluates the actual `fit_bundle`, serving loaders and shared feature builder. Code, dataset and artifact SHA256 hashes are recorded. The earlier `model_evaluation.json` describes offline pipelines and must not be substituted for serving metrics.

## Reproduce

Environment: Python3.13.11, sklearn1.8.0; NumPy/pandas versions in JSON. From `backend/`:

```powershell
../.venv/Scripts/python.exe -m app.scripts.evaluate_serving
# Regenerate and publish LOCALLY only after calibration acceptance:
../.venv/Scripts/python.exe -m app.scripts.evaluate_serving --publish-classifier
../.venv/Scripts/python.exe -m pytest tests/test_ml.py tests/test_ml_serving_evidence.py ../ml/tests -q -o addopts=
```

Without publication flag, artifacts remain untouched. CSV trajectories under `ml/data/synthetic/serving_evaluation/` are regenerated deterministically (Git ignored). No network, database or real-data training. Training uses one thread. This recorded run completed successfully. A second repetition encountered host memory exhaustion during training, before changing the successful artifact/evidence.

## Actual runtime fitter on future holdout

Direct invocation of `app.modules.ml.service.fit_bundle`: IF60 on six sensors; AE16 with8/4/8 layers, max_iter200. One contiguous labelled-normal interval in the first50% of seed42 was selected, capped at833 rows (roughly runtime5000 sensor rows/6 sensors): 2025-01-15T12:41Z through2025-01-16T02:33Z. No normal runs were concatenated across faults. Test starts2025-02-28T13:04Z, after65% of the trajectory plus64 purge rows. No tuning on test. AE threshold remains runtime in-sample P99; deliberately not improved merely for evaluation.

| Runtime model | Precision | Recall | F1 | ROC AUC | Normal FPR |
|---|---:|---:|---:|---:|---:|
| IF60 | 0.7000 | 1.0000 | 0.8235 | 0.6588 | 1.0000 |
| AE16 | 0.7104 | 1.0000 | 0.8307 | 0.9945 | 0.9923 |

**Negative result: thresholds fail to generalize across this trajectory's future drift.** Recall100% accompanies almost everything flagged anomalous; it is not operational acceptance. The generator increases wear before changing the label to bearing_wear. This experiment describes a freshly fitted runtime-equivalent bundle, NOT the F01/F02 artifacts. No MTR-001 baseline artifact was published from it. Recalibration and independent machines remain necessary; no adjustment to test was performed.

## Real shipped F01/F02

Loaded via `MlService._load_shipped`, never retrained. Real source has7183 rows per motor,2026-05-19 11:46:10.921 through15:43:14.082 (source timestamps have no timezone). Source/artifact hashes in JSON.

| Artifact | Baseline flagged | Baseline rate | AE flagged | AE rate |
|---|---:|---:|---:|---:|
| MTR-F01 | 215/7183 | 2.9932% | 72/7168 | 1.0045% |
| MTR-F02 | 210/7183 | 2.9236% | 72/7168 | 1.0045% |

These are descriptive flag rates on unlabelled history, potentially original training data. **NOT FPR, recall or holdout validation.** No real-fault labels invented. F01/F02 remain unchanged. The legacy training entry point now requires both `--train-real-baselines --confirm-real-history-normal` to train them; its default trains only the synthetic classifier. Human attestation does not create ground truth.

## Classifier actually served in MTR-001

New `backend/app/modules/ml/artifacts/fault_classifier.joblib`: shared runtime `build_fault_features` (10 vibration/temperature features), forest80 trees/depth16/seed42. All five classes in training. Three separately generated COMPLETE129600-row trajectories:

- Train seed42:2025-01-01 through2025-03-31.
- Calibration/acceptance seed43:2025-05-01 through2025-07-29.
- Test seed44:2025-09-01 through2025-11-29.

No shared timestamps/windows/readings across sets. **Independence is in random noise; physics and fault schedule are identical.** Separate dates do not establish independent machines or regimes. No industrial generalization claim.

Predeclared gate: calibration macroF1>=0.85 plus all five classes. Obtained0.905491; selection frozen before test, with no calibration/test refit. Held-out test macroF1=0.902241, accuracy=0.998542. Class recall: bearing_wear0.999490; normal0.999938; overload0.983778; spike0.354430; unbalance1.000000. Poor spike recall is explicit: spikes can occur in voltage/current/rotation, absent from allowed classifier features.

Served artifact SHA256: `1b7e887101dc1d454634fb5fc8ada5c185c4a542366bcee302957d3d49843546`. After local publication, the actual loader reloaded it and every test prediction matched. `fault_classifier_metrics.json` carries matching hash/protocol. A running backend process needs restart to clear its cached prior classifier. New processes load the new file. No remote deployment.

Prior artifact SHA256 `90b753c2adf037e21fcc022956af58236f9dc8900c83b21d4c5f5195a76b98fb`: macroF1=0.982285 on seed42 replay (may contain training, NOT holdout),0.892732 on fresh seed44. Recorded before replacement in main JSON and `legacy_classifier_evaluation.json`. Comparative test improvement was not used for candidate selection.

No calibrated probabilities (confidence=max predict_proba), labelled real failures, IID confidence intervals or RUL validation. Overlapping windows within each test are correlated. These limitations preclude industrial validation claims irrespective of engineering score.

## Verification

17 tests passed in2.22s,2 ConvergenceWarnings for fixture AE16 training at200 iterations. Four new tests reject unconfirmed real-data training, tie evidence to exact artifact hashes and compare replay results with `predict_baseline`, `predict_anomaly`, `predict_fault`. Classification remains unavailable on F01/F02 by contract.

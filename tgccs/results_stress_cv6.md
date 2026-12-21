# Stress test: degraded predictors (epsilon=0.3, alpha=0.1, 6-fold workload CV)

Regret and harm use the expected (mean over repetitions) outcome; 'violation (theorem)' uses the same-run
outcome that Theorem thm:safety bounds by alpha.

| predictor | method | regret | collateral harm | violation (mean outcome) | violation (theorem, same-run) | acted | conformal q | test coverage |
|---|---|---|---|---|---|---|---|---|
| fitted (reference) | intuitive rule | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| fitted (reference) | intuitive rule (with RAN grant) | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| fitted (reference) | model only (no gate, no conformal, no pruning) | 0.101 | 0.000 | 0.000 | 0.000 | 1.00 | - | - |
| fitted (reference) | per-action conformal gate (OpenTwin-style) | 0.097 | 0.000 | 0.000 | 0.000 | 1.00 | - | - |
| fitted (reference) | per-action conformal + gate + pruning | 0.087 | 0.000 | 0.000 | 0.000 | 0.98 | - | - |
| fitted (reference) | TG-CCS | 0.222 | 0.000 | 0.000 | 0.000 | 0.81 | 0.115 | 0.98 |
| capacity over-estimated 30% (eta=1.3) | intuitive rule | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| capacity over-estimated 30% (eta=1.3) | intuitive rule (with RAN grant) | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| capacity over-estimated 30% (eta=1.3) | model only (no gate, no conformal, no pruning) | 0.630 | 0.019 | 0.056 | 0.022 | 0.67 | - | - |
| capacity over-estimated 30% (eta=1.3) | per-action conformal gate (OpenTwin-style) | 0.641 | 0.019 | 0.056 | 0.022 | 0.67 | - | - |
| capacity over-estimated 30% (eta=1.3) | per-action conformal + gate + pruning | 0.755 | 0.019 | 0.056 | 0.033 | 0.61 | - | - |
| capacity over-estimated 30% (eta=1.3) | TG-CCS | 0.865 | 0.019 | 0.056 | 0.033 | 0.39 | 0.420 | 0.90 |
| capacity under-estimated 30% (eta=0.7) | intuitive rule | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| capacity under-estimated 30% (eta=0.7) | intuitive rule (with RAN grant) | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| capacity under-estimated 30% (eta=0.7) | model only (no gate, no conformal, no pruning) | 0.105 | 0.000 | 0.000 | 0.022 | 1.00 | - | - |
| capacity under-estimated 30% (eta=0.7) | per-action conformal gate (OpenTwin-style) | 0.220 | 0.000 | 0.000 | 0.022 | 1.00 | - | - |
| capacity under-estimated 30% (eta=0.7) | per-action conformal + gate + pruning | 0.392 | 0.000 | 0.000 | 0.022 | 0.76 | - | - |
| capacity under-estimated 30% (eta=0.7) | TG-CCS | 0.722 | 0.000 | 0.000 | 0.022 | 0.31 | 0.344 | 0.97 |
| camera delay outside N6 ignored (d_v0=0) | intuitive rule | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| camera delay outside N6 ignored (d_v0=0) | intuitive rule (with RAN grant) | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| camera delay outside N6 ignored (d_v0=0) | model only (no gate, no conformal, no pruning) | 0.164 | 0.019 | 0.056 | 0.022 | 1.00 | - | - |
| camera delay outside N6 ignored (d_v0=0) | per-action conformal gate (OpenTwin-style) | 0.276 | 0.019 | 0.056 | 0.022 | 1.00 | - | - |
| camera delay outside N6 ignored (d_v0=0) | per-action conformal + gate + pruning | 0.378 | 0.019 | 0.056 | 0.022 | 0.86 | - | - |
| camera delay outside N6 ignored (d_v0=0) | TG-CCS | 0.592 | 0.019 | 0.056 | 0.022 | 0.50 | 0.376 | 0.91 |
| camera delay outside N6 doubled (d_v0=0.06) | intuitive rule | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | intuitive rule (with RAN grant) | 0.551 | 0.011 | 0.033 | 0.011 | 0.49 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | model only (no gate, no conformal, no pruning) | 0.198 | 0.019 | 0.056 | 0.022 | 1.00 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | per-action conformal gate (OpenTwin-style) | 0.310 | 0.019 | 0.056 | 0.022 | 1.00 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | per-action conformal + gate + pruning | 0.551 | 0.011 | 0.033 | 0.011 | 0.62 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | TG-CCS | 0.475 | 0.011 | 0.033 | 0.011 | 0.62 | 0.089 | 0.96 |

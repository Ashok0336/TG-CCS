# Stress test: degraded predictors (epsilon=0.3, alpha=0.1, 6-fold workload CV)

Regret and harm use the expected (mean over repetitions) outcome; 'violation (theorem)' uses the same-run
outcome that Theorem thm:safety bounds by alpha.

| predictor | method | regret | collateral harm | violation (mean outcome) | violation (theorem, same-run) | acted | conformal q | test coverage |
|---|---|---|---|---|---|---|---|---|
| fitted (reference) | intuitive rule | 5933.589 | 0.000 | 0.000 | 0.000 | 0.00 | - | - |
| fitted (reference) | intuitive rule (with RAN grant) | 0.867 | 0.000 | 0.000 | 0.044 | 1.00 | - | - |
| fitted (reference) | model only (no gate, no conformal, no pruning) | 0.076 | 0.000 | 0.000 | 0.067 | 1.00 | - | - |
| fitted (reference) | per-action conformal gate (OpenTwin-style) | 649.179 | 0.000 | 0.000 | 0.056 | 1.00 | - | - |
| fitted (reference) | per-action conformal + gate + pruning | 649.179 | 0.000 | 0.000 | 0.056 | 1.00 | - | - |
| fitted (reference) | TG-CCS | 1337.392 | 0.000 | 0.000 | 0.044 | 0.78 | 0.160 | 0.86 |
| capacity over-estimated 30% (eta=1.3) | intuitive rule | 5933.589 | 0.000 | 0.000 | 0.000 | 0.00 | - | - |
| capacity over-estimated 30% (eta=1.3) | intuitive rule (with RAN grant) | 0.867 | 0.000 | 0.000 | 0.044 | 1.00 | - | - |
| capacity over-estimated 30% (eta=1.3) | model only (no gate, no conformal, no pruning) | 0.385 | 0.000 | 0.000 | 0.122 | 1.00 | - | - |
| capacity over-estimated 30% (eta=1.3) | per-action conformal gate (OpenTwin-style) | 905.926 | 0.000 | 0.000 | 0.100 | 0.94 | - | - |
| capacity over-estimated 30% (eta=1.3) | per-action conformal + gate + pruning | 905.926 | 0.000 | 0.000 | 0.100 | 0.94 | - | - |
| capacity over-estimated 30% (eta=1.3) | TG-CCS | 2966.283 | 0.000 | 0.000 | 0.078 | 0.50 | 0.203 | 0.83 |
| capacity under-estimated 30% (eta=0.7) | intuitive rule | 5933.589 | 0.000 | 0.000 | 0.000 | 0.00 | - | - |
| capacity under-estimated 30% (eta=0.7) | intuitive rule (with RAN grant) | 0.867 | 0.000 | 0.000 | 0.044 | 1.00 | - | - |
| capacity under-estimated 30% (eta=0.7) | model only (no gate, no conformal, no pruning) | 0.054 | 0.000 | 0.000 | 0.078 | 1.00 | - | - |
| capacity under-estimated 30% (eta=0.7) | per-action conformal gate (OpenTwin-style) | 977.386 | 0.000 | 0.000 | 0.067 | 1.00 | - | - |
| capacity under-estimated 30% (eta=0.7) | per-action conformal + gate + pruning | 977.386 | 0.000 | 0.000 | 0.067 | 1.00 | - | - |
| capacity under-estimated 30% (eta=0.7) | TG-CCS | 1010.574 | 0.000 | 0.000 | 0.067 | 0.83 | 0.206 | 0.84 |
| camera delay outside N6 ignored (d_v0=0) | intuitive rule | 5933.589 | 0.000 | 0.000 | 0.000 | 0.00 | - | - |
| camera delay outside N6 ignored (d_v0=0) | intuitive rule (with RAN grant) | 0.867 | 0.000 | 0.000 | 0.044 | 1.00 | - | - |
| camera delay outside N6 ignored (d_v0=0) | model only (no gate, no conformal, no pruning) | 0.271 | 0.000 | 0.000 | 0.078 | 1.00 | - | - |
| camera delay outside N6 ignored (d_v0=0) | per-action conformal gate (OpenTwin-style) | 971.831 | 0.000 | 0.000 | 0.056 | 0.89 | - | - |
| camera delay outside N6 ignored (d_v0=0) | per-action conformal + gate + pruning | 971.831 | 0.000 | 0.000 | 0.056 | 0.89 | - | - |
| camera delay outside N6 ignored (d_v0=0) | TG-CCS | 1656.059 | 0.000 | 0.000 | 0.056 | 0.72 | 0.184 | 0.83 |
| camera delay outside N6 doubled (d_v0=0.06) | intuitive rule | 5933.589 | 0.000 | 0.000 | 0.000 | 0.00 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | intuitive rule (with RAN grant) | 0.867 | 0.000 | 0.000 | 0.044 | 1.00 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | model only (no gate, no conformal, no pruning) | 0.076 | 0.000 | 0.000 | 0.067 | 1.00 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | per-action conformal gate (OpenTwin-style) | 977.444 | 0.000 | 0.000 | 0.056 | 0.94 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | per-action conformal + gate + pruning | 977.444 | 0.000 | 0.000 | 0.056 | 0.94 | - | - |
| camera delay outside N6 doubled (d_v0=0.06) | TG-CCS | 1337.392 | 0.000 | 0.000 | 0.044 | 0.78 | 0.161 | 0.86 |
| RAN: camera side effect ignored | intuitive rule | 5933.589 | 0.000 | 0.000 | 0.000 | 0.00 | - | - |
| RAN: camera side effect ignored | intuitive rule (with RAN grant) | 0.867 | 0.000 | 0.000 | 0.044 | 1.00 | - | - |
| RAN: camera side effect ignored | model only (no gate, no conformal, no pruning) | 0.066 | 0.000 | 0.000 | 0.067 | 1.00 | - | - |
| RAN: camera side effect ignored | per-action conformal gate (OpenTwin-style) | 649.179 | 0.000 | 0.000 | 0.056 | 1.00 | - | - |
| RAN: camera side effect ignored | per-action conformal + gate + pruning | 649.179 | 0.000 | 0.000 | 0.056 | 1.00 | - | - |
| RAN: camera side effect ignored | TG-CCS | 1010.586 | 0.000 | 0.000 | 0.056 | 0.83 | 0.189 | 0.88 |
| RAN: effects 50% too optimistic | intuitive rule | 5933.589 | 0.000 | 0.000 | 0.000 | 0.00 | - | - |
| RAN: effects 50% too optimistic | intuitive rule (with RAN grant) | 0.867 | 0.000 | 0.000 | 0.044 | 1.00 | - | - |
| RAN: effects 50% too optimistic | model only (no gate, no conformal, no pruning) | 0.099 | 0.000 | 0.000 | 0.067 | 1.00 | - | - |
| RAN: effects 50% too optimistic | per-action conformal gate (OpenTwin-style) | 649.203 | 0.000 | 0.000 | 0.056 | 1.00 | - | - |
| RAN: effects 50% too optimistic | per-action conformal + gate + pruning | 649.203 | 0.000 | 0.000 | 0.056 | 1.00 | - | - |
| RAN: effects 50% too optimistic | TG-CCS | 1337.415 | 0.000 | 0.000 | 0.044 | 0.78 | 0.168 | 0.84 |

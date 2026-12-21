# Additional statistics (bootstrap CIs, Wilcoxon, futile actions, ranking, recovery)

### R2 6-fold CV

| method | mean regret [95 % cluster-bootstrap CI] | Wilcoxon vs TG-CCS (p) | futile-action rate |
|---|---|---|---|
| no action | 0.958 [0.890, 0.998] | 4.2e-16 | - |
| intuitive rule | 0.551 [0.366, 0.740] | 1.3e-05 | 0/44 |
| intuitive rule (with RAN grant) | 0.551 [0.366, 0.740] | 1.3e-05 | 0/44 |
| model only (no gate, no conformal, no pruning) | 0.101 [0.038, 0.182] | 0.55 | 19/90 |
| learned policy (k-NN) | 0.410 [0.189, 0.668] | 0.0033 | 19/82 |
| per-action conformal gate (OpenTwin-style) | 0.097 [0.034, 0.179] | 0.22 | 19/90 |
| per-action conformal + gate + pruning | 0.087 [0.022, 0.169] | 0.0043 | 19/88 |
| TG-CCS | 0.222 [0.070, 0.400] | - | 16/73 |
| TG-CCS (certify top-3) | 0.222 [0.070, 0.400] | identical | 16/73 |
| TG-CCS (certify all) | 0.545 [0.329, 0.753] | 2.1e-06 | 9/43 |
| TG-CCS without gate | 0.222 [0.070, 0.400] | identical | 16/73 |
| TG-CCS without conformal test | 0.088 [0.023, 0.170] | 0.0068 | 19/88 |
| TG-CCS without pruning | 0.232 [0.081, 0.409] | 0.011 | 16/75 |
| TG-CCS without discard | 0.430 [0.222, 0.651] | 0.016 | 8/48 |
| TG-CCS without application action | 0.222 [0.070, 0.400] | identical | 16/73 |

### R2 fixed split

| method | mean regret [95 % cluster-bootstrap CI] | Wilcoxon vs TG-CCS (p) | futile-action rate |
|---|---|---|---|
| no action | 0.994 [0.983, 1.000] | 1.9e-09 | - |
| intuitive rule | 0.628 [0.300, 0.894] | 3.5e-05 | 0/11 |
| intuitive rule (with RAN grant) | 0.628 [0.300, 0.894] | 3.5e-05 | 0/11 |
| model only (no gate, no conformal, no pruning) | 0.099 [0.015, 0.214] | 0.33 | 7/30 |
| learned policy (k-NN) | 0.121 [0.035, 0.226] | 0.46 | 7/30 |
| per-action conformal gate (OpenTwin-style) | 0.099 [0.015, 0.214] | 0.33 | 7/30 |
| per-action conformal + gate + pruning | 0.090 [0.006, 0.203] | identical | 7/30 |
| TG-CCS | 0.090 [0.006, 0.203] | - | 7/30 |
| TG-CCS (certify top-3) | 0.090 [0.006, 0.203] | identical | 7/30 |
| TG-CCS (certify all) | 0.090 [0.006, 0.203] | identical | 7/30 |
| TG-CCS without gate | 0.090 [0.006, 0.203] | identical | 7/30 |
| TG-CCS without conformal test | 0.090 [0.006, 0.203] | identical | 7/30 |
| TG-CCS without pruning | 0.099 [0.015, 0.214] | 0.33 | 7/30 |
| TG-CCS without discard | 0.000 [0.000, 0.000] | 0.0019 | 7/30 |
| TG-CCS without application action | 0.090 [0.006, 0.203] | identical | 7/30 |

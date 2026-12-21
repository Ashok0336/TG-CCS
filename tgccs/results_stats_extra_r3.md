# Additional statistics (bootstrap CIs, Wilcoxon, futile actions, ranking, recovery)

### R3-RAN 6-fold CV

| method | mean regret [95 % cluster-bootstrap CI] | Wilcoxon vs TG-CCS (p) | futile-action rate |
|---|---|---|---|
| no action | 5933.589 [5846.780, 6013.028] | 4.9e-15 | - |
| intuitive rule | 5933.589 [5846.780, 6013.028] | 4.9e-15 | - |
| intuitive rule (with RAN grant) | 0.867 [0.764, 0.965] | 0.078 | 0/90 |
| model only (no gate, no conformal, no pruning) | 0.076 [0.022, 0.139] | 0.00057 | 0/90 |
| learned policy (k-NN) | 0.086 [0.039, 0.137] | 0.0014 | 0/90 |
| per-action conformal gate (OpenTwin-style) | 649.179 [0.074, 1674.934] | 0.25 | 0/90 |
| per-action conformal + gate + pruning | 679.260 [0.074, 1702.203] | 0.06 | 0/85 |
| TG-CCS | 1337.392 [328.351, 2646.153] | - | 0/70 |
| TG-CCS (certify top-3) | 3642.306 [2306.060, 4963.576] | 2.2e-12 | 0/35 |
| TG-CCS (certify all) | 5933.589 [5846.780, 6013.028] | 4.9e-15 | - |
| TG-CCS without gate | 1337.392 [328.351, 2646.153] | identical | 0/70 |
| TG-CCS without conformal test | 0.076 [0.022, 0.139] | 0.00057 | 0/90 |
| TG-CCS without pruning | 1337.392 [328.351, 2646.153] | identical | 0/70 |
| TG-CCS without discard | 1010.885 [0.481, 2036.938] | 0.00015 | 0/75 |
| TG-CCS without application action | 1337.392 [328.351, 2646.153] | identical | 0/70 |

### R3-RAN fixed split

| method | mean regret [95 % cluster-bootstrap CI] | Wilcoxon vs TG-CCS (p) | futile-action rate |
|---|---|---|---|
| no action | 5964.763 [5855.175, 6083.442] | 1.9e-09 | - |
| intuitive rule | 5964.763 [5855.175, 6083.442] | 1.9e-09 | - |
| intuitive rule (with RAN grant) | 0.904 [0.794, 0.984] | 1.9e-09 | 0/30 |
| model only (no gate, no conformal, no pruning) | 0.077 [0.000, 0.203] | identical | 0/30 |
| learned policy (k-NN) | 0.086 [0.003, 0.186] | 0.6 | 0/30 |
| per-action conformal gate (OpenTwin-style) | 0.063 [0.000, 0.189] | 0.12 | 0/30 |
| per-action conformal + gate + pruning | 0.063 [0.000, 0.189] | 0.12 | 0/30 |
| TG-CCS | 0.077 [0.000, 0.203] | - | 0/30 |
| TG-CCS (certify top-3) | 5964.763 [5855.175, 6083.442] | 1.9e-09 | - |
| TG-CCS (certify all) | 5964.763 [5855.175, 6083.442] | 1.9e-09 | - |
| TG-CCS without gate | 0.077 [0.000, 0.203] | identical | 0/30 |
| TG-CCS without conformal test | 0.077 [0.000, 0.203] | identical | 0/30 |
| TG-CCS without pruning | 0.077 [0.000, 0.203] | identical | 0/30 |
| TG-CCS without discard | 0.583 [0.269, 0.875] | 3.4e-06 | 0/30 |
| TG-CCS without application action | 0.077 [0.000, 0.203] | identical | 0/30 |

### RQ4 ranking quality (R3-RAN, 6-fold CV, 90 test runs, 19 actions)

Kendall's tau (predicted vs measured cost): mean 0.699, median 0.686, min 0.504; top-1 hit rate (predicted best = measured best): 60/90 = 0.67

### Closed loop: robot time to recovery (s from run start; '-' = not recovered)

| scenario | policy | per run | median |
|---|---|---|---|
| camera_increase | model | 6, 6, 5, 5, 5 | 5 |
| camera_increase | none | -, -, -, -, - | - |
| camera_increase | rule | -, -, -, -, - | - |
| camera_increase | tgccs | 24, 24, 23, 23, 23 | 23 |
| camera_increase | tgccs_e04a02 | 6, 6, 5, 5, 5 | 5 |
| ran_contention | model | 5, 5, 5, 5, 5 | 5 |
| ran_contention | none | -, -, -, -, - | - |
| ran_contention | rule | -, -, -, -, - | - |
| ran_contention | tgccs | 5, 5, 5, 5, 5 | 5 |
| ran_contention | tgccs_e04a02 | 5, 5, 5, 5, 5 | 5 |
| sensor_burst | model | 5, 5, 5, 5, 5 | 5 |
| sensor_burst | none | -, -, -, -, - | - |
| sensor_burst | rule | -, -, -, -, - | - |
| sensor_burst | tgccs | 5, 5, 5, 5, 5 | 5 |
| sensor_burst | tgccs_e04a02 | 5, 5, 5, 5, 5 | 5 |

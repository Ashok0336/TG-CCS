# R5 confirmatory test (models fitted and calibrated on the training campaign only)

432 ok rows, 36 complete units, 12 workloads, 12 actions; epsilon=0.3, alpha=0.1, cost scale = ratio, weights {'control': 10.0, 'camera': 3.0, 'sensors': 1.0}; calibration share of non-test workloads 0.50.

## A. No-action state per disturbance (mean violation ratio over workloads and repetitions)

| disturbance | workloads | robot miss | camera late | sensor violation | threatened service (runs) | harm possible |
|---|---|---|---|---|---|---|
| D1_n6_capacity_drop | 3 | 0.000 | 0.575 | 0.047 | {'camera': 7, 'none': 2} | 9/9 |
| D2_sensor_burst | 3 | 0.000 | 0.000 | 0.736 | {'sensors': 7, 'none': 2} | 9/9 |
| D3_camera_surge_n6 | 3 | 0.000 | 0.659 | 0.005 | {'camera': 9} | 9/9 |
| D4_camera_surge_radio | 3 | 0.000 | 0.516 | 0.030 | {'camera': 9} | 9/9 |

## B. RQ1: collateral harm on services that were healthy before the action (workload means)

Harm = the healthy service's violation ratio rises by more than 0.10 (noticeable) / more than epsilon (beyond tolerance).

| action | domain | fixes the threatened service (viol. falls by > 0.10) | healthy service harmed > 0.10 | harmed > epsilon |
|---|---|---|---|---|
| realloc_cam | N6 | 6/10 = 0.60 [0.26, 0.88] | 7/10 = 0.70 [0.35, 0.93] | 7/10 = 0.70 [0.35, 0.93] |
| realloc_s_small | N6 | 3/10 = 0.30 [0.07, 0.65] | 1/10 = 0.10 [0.00, 0.45] | 1/10 = 0.10 [0.00, 0.45] |
| realloc_s_large | N6 | 3/10 = 0.30 [0.07, 0.65] | 2/10 = 0.20 [0.03, 0.56] | 1/10 = 0.10 [0.00, 0.45] |
| headdrop_20 | N6 | 4/10 = 0.40 [0.12, 0.74] | 5/10 = 0.50 [0.19, 0.81] | 0/10 = 0.00 [0.00, 0.31] |
| realloc_s_small_headdrop_20 | N6 | 2/10 = 0.20 [0.03, 0.56] | 2/10 = 0.20 [0.03, 0.56] | 0/10 = 0.00 [0.00, 0.31] |
| cam_rate_60 | application | 8/10 = 0.80 [0.44, 0.97] | 0/22 = 0.00 [0.00, 0.15] | 0/22 = 0.00 [0.00, 0.15] |
| ran_mmtc_ul40 | RAN | 2/10 = 0.20 [0.03, 0.56] | 0/22 = 0.00 [0.00, 0.15] | 0/22 = 0.00 [0.00, 0.15] |
| ran_embb_ul60 | RAN | 2/10 = 0.20 [0.03, 0.56] | 4/22 = 0.18 [0.05, 0.40] | 1/22 = 0.05 [0.00, 0.23] |
| ran_mmtc_ul40_cam_rate_60 | cross-domain | 8/10 = 0.80 [0.44, 0.97] | 0/22 = 0.00 [0.00, 0.15] | 0/22 = 0.00 [0.00, 0.15] |
| realloc_cam_cam_rate_60 | N6 + application | 7/10 = 0.70 [0.35, 0.93] | 2/22 = 0.09 [0.01, 0.29] | 0/22 = 0.00 [0.00, 0.15] |
| ran_mmtc_ul40_headdrop_20 | cross-domain | 4/10 = 0.40 [0.12, 0.74] | 0/22 = 0.00 [0.00, 0.15] | 0/22 = 0.00 [0.00, 0.15] |

## C. RQ2: where the threatened service's delay arises and which domain fixes it

| disturbance | threatened | telemetry share RAN / UPF / N6 (mean) | dominant segment (workloads) | best reachable violation per domain: N6 / application / RAN / cross-domain |
|---|---|---|---|---|
| D1_n6_capacity_drop | camera | 0.46 / 0.00 / 0.54 | {'N6': 3} | 0.46 / 0.00 / 0.55 / 0.00 |
| D2_sensor_burst | sensors | 0.14 / 0.00 / 0.85 | {'N6': 3} | 0.00 / 0.66 / 0.67 / 0.08 |
| D3_camera_surge_n6 | camera | 0.40 / 0.00 / 0.59 | {'RAN': 1, 'N6': 2} | 0.55 / 0.00 / 0.76 / 0.00 |
| D4_camera_surge_radio | camera | 0.75 / 0.00 / 0.25 | {'RAN': 3} | 0.24 / 0.00 / 0.28 / 0.00 |

## D. Decision quality, confirmatory: 12 training / 12 calibration workloads from the training campaign, 12 new test workloads (36 test runs)

Regret/harm use the mean outcome over repetitions; 'safety violation (same run)' is the event Theorem 1 bounds by alpha.

| method | acted | mean regret | regret when acted | regret when not acted | collateral harm | safety violation (mean outcome) | safety violation (same run) [95 % CI] |
|---|---|---|---|---|---|---|---|
| no action | 0.00 | 0.925 | nan | 0.925 | 0.000 | 0.000 | 0/36 = 0.00 [0.00, 0.10] |
| intuitive rule | 0.89 | 1.190 | 1.324 | 0.116 | 0.532 | 0.778 | 27/36 = 0.75 [0.58, 0.88] |
| model only (no gate, no conformal) | 0.69 | 0.479 | 0.454 | 0.536 | 0.187 | 0.278 | 10/36 = 0.28 [0.14, 0.45] |
| learned policy (k-NN) | 0.94 | 0.371 | 0.380 | 0.209 | 0.067 | 0.083 | 2/36 = 0.06 [0.01, 0.19] |
| per-action conformal gate (OpenTwin-style) | 0.69 | 0.372 | 0.300 | 0.536 | 0.000 | 0.000 | 0/36 = 0.00 [0.00, 0.10] |
| per-action conformal + gate | 0.69 | 0.372 | 0.300 | 0.536 | 0.000 | 0.000 | 0/36 = 0.00 [0.00, 0.10] |
| TG-CCS | 0.69 | 0.387 | 0.322 | 0.536 | 0.019 | 0.028 | 1/36 = 0.03 [0.00, 0.15] |
| TG-CCS (workload-level quantile) | 0.69 | 0.387 | 0.322 | 0.536 | 0.019 | 0.028 | 1/36 = 0.03 [0.00, 0.15] |
| TG-CCS (certify top-3) | 0.69 | 0.387 | 0.322 | 0.536 | 0.019 | 0.028 | 1/36 = 0.03 [0.00, 0.15] |
| TG-CCS (certify all) | 0.00 | 0.925 | nan | 0.925 | 0.000 | 0.000 | 0/36 = 0.00 [0.00, 0.10] |
| TG-CCS without gate | 0.00 | 0.925 | nan | 0.925 | 0.000 | 0.000 | 0/36 = 0.00 [0.00, 0.10] |
| TG-CCS without conformal test | 0.69 | 0.387 | 0.322 | 0.536 | 0.019 | 0.028 | 1/36 = 0.03 [0.00, 0.15] |
| TG-CCS without discard | 0.69 | 0.387 | 0.322 | 0.536 | 0.019 | 0.028 | 1/36 = 0.03 [0.00, 0.15] |
| TG-CCS without application action | 0.00 | 0.925 | nan | 0.925 | 0.000 | 0.000 | 0/36 = 0.00 [0.00, 0.10] |

### Per-service outcome of the chosen action (mean violation; regret = chosen minus cost-optimal action)

| method | robot miss | camera late | sensor violation | robot regret | camera regret | sensor regret | harm possible |
|---|---|---|---|---|---|---|---|
| no action | 0.000 | 0.438 | 0.205 | +0.000 | +0.421 | +0.163 | 1.00 |
| intuitive rule | 0.000 | 0.359 | 0.706 | +0.000 | +0.342 | +0.664 | 1.00 |
| model only (no gate, no conformal) | 0.000 | 0.034 | 0.470 | +0.000 | +0.017 | +0.428 | 1.00 |
| learned policy (k-NN) | 0.000 | 0.139 | 0.013 | +0.000 | +0.122 | -0.029 | 1.00 |
| per-action conformal gate (OpenTwin-style) | 0.000 | 0.091 | 0.192 | +0.000 | +0.074 | +0.150 | 1.00 |
| per-action conformal + gate | 0.000 | 0.091 | 0.192 | +0.000 | +0.074 | +0.150 | 1.00 |
| TG-CCS | 0.000 | 0.087 | 0.220 | +0.000 | +0.070 | +0.178 | 1.00 |
| TG-CCS (workload-level quantile) | 0.000 | 0.087 | 0.220 | +0.000 | +0.070 | +0.178 | 1.00 |
| TG-CCS (certify top-3) | 0.000 | 0.087 | 0.220 | +0.000 | +0.070 | +0.178 | 1.00 |
| TG-CCS (certify all) | 0.000 | 0.438 | 0.205 | +0.000 | +0.421 | +0.163 | 1.00 |
| TG-CCS without gate | 0.000 | 0.438 | 0.205 | +0.000 | +0.421 | +0.163 | 1.00 |
| TG-CCS without conformal test | 0.000 | 0.087 | 0.220 | +0.000 | +0.070 | +0.178 | 1.00 |
| TG-CCS without discard | 0.000 | 0.087 | 0.220 | +0.000 | +0.070 | +0.178 | 1.00 |
| TG-CCS without application action | 0.000 | 0.438 | 0.205 | +0.000 | +0.421 | +0.163 | 1.00 |

### Futile actions (chosen action does not reduce the threatened service's violation by > 0.10)

| method | futile / acted |
|---|---|
| no action | 0/0 |
| intuitive rule | 7/32 |
| model only (no gate, no conformal) | 4/25 |
| learned policy (k-NN) | 7/34 |
| per-action conformal gate (OpenTwin-style) | 7/25 |
| per-action conformal + gate | 7/25 |
| TG-CCS | 7/25 |
| TG-CCS (workload-level quantile) | 7/25 |
| TG-CCS (certify top-3) | 7/25 |
| TG-CCS (certify all) | 0/0 |
| TG-CCS without gate | 0/0 |
| TG-CCS without conformal test | 7/25 |
| TG-CCS without discard | 7/25 |
| TG-CCS without application action | 0/0 |

### TG-CCS vs each method, workloads as units (Wilcoxon signed-rank on per-workload mean regret)

| method | workloads where TG-CCS regret is lower / equal / higher | p (two-sided) |
|---|---|---|
| no action | 6 / 3 / 3 | 0.116 |
| intuitive rule | 9 / 1 / 2 | 0.031 |
| model only (no gate, no conformal) | 3 / 9 / 0 | 0.174 |
| learned policy (k-NN) | 4 / 1 / 7 | 0.724 |
| per-action conformal gate (OpenTwin-style) | 0 / 11 / 1 | 0.606 |
| per-action conformal + gate | 0 / 11 / 1 | 0.606 |
| TG-CCS (workload-level quantile) | 0 / 12 / 0 | identical |
| TG-CCS (certify top-3) | 0 / 12 / 0 | identical |
| TG-CCS (certify all) | 6 / 3 / 3 | 0.116 |
| TG-CCS without gate | 6 / 3 / 3 | 0.116 |
| TG-CCS without conformal test | 0 / 12 / 0 | identical |
| TG-CCS without discard | 0 / 12 / 0 | identical |
| TG-CCS without application action | 6 / 3 / 3 | 0.116 |

### E2. Same-run safety violations, runs and workloads as units

| method | runs violated | workloads violated |
|---|---|---|
| no action | 0/36 = 0.00 [0.00, 0.10] | 0/12 = 0.00 [0.00, 0.26] |
| intuitive rule | 27/36 = 0.75 [0.58, 0.88] | 10/12 = 0.83 [0.52, 0.98] |
| model only (no gate, no conformal) | 10/36 = 0.28 [0.14, 0.45] | 4/12 = 0.33 [0.10, 0.65] |
| learned policy (k-NN) | 2/36 = 0.06 [0.01, 0.19] | 1/12 = 0.08 [0.00, 0.38] |
| per-action conformal gate (OpenTwin-style) | 0/36 = 0.00 [0.00, 0.10] | 0/12 = 0.00 [0.00, 0.26] |
| per-action conformal + gate | 0/36 = 0.00 [0.00, 0.10] | 0/12 = 0.00 [0.00, 0.26] |
| TG-CCS | 1/36 = 0.03 [0.00, 0.15] | 1/12 = 0.08 [0.00, 0.38] |
| TG-CCS (workload-level quantile) | 1/36 = 0.03 [0.00, 0.15] | 1/12 = 0.08 [0.00, 0.38] |
| TG-CCS (certify top-3) | 1/36 = 0.03 [0.00, 0.15] | 1/12 = 0.08 [0.00, 0.38] |
| TG-CCS (certify all) | 0/36 = 0.00 [0.00, 0.10] | 0/12 = 0.00 [0.00, 0.26] |
| TG-CCS without gate | 0/36 = 0.00 [0.00, 0.10] | 0/12 = 0.00 [0.00, 0.26] |
| TG-CCS without conformal test | 1/36 = 0.03 [0.00, 0.15] | 1/12 = 0.08 [0.00, 0.38] |
| TG-CCS without discard | 1/36 = 0.03 [0.00, 0.15] | 1/12 = 0.08 [0.00, 0.38] |
| TG-CCS without application action | 0/36 = 0.00 [0.00, 0.10] | 0/12 = 0.00 [0.00, 0.26] |

### E3. Regret, TG-CCS vs the four primary baselines (Wilcoxon, Holm-corrected over the four)

| TG-CCS version | baseline | mean regret TG-CCS / baseline | lower / equal / higher | p | p (Holm) | significant |
|---|---|---|---|---|---|---|
| TG-CCS | intuitive rule | 0.387 / 1.190 | 9 / 1 / 2 | 0.031 | 0.124 | no |
| TG-CCS | model only (no gate, no conformal) | 0.387 / 0.479 | 3 / 9 / 0 | 0.174 | 0.523 | no |
| TG-CCS | learned policy (k-NN) | 0.387 / 0.371 | 4 / 1 / 7 | 0.724 | 1 | no |
| TG-CCS | per-action conformal gate (OpenTwin-style) | 0.387 / 0.372 | 0 / 11 / 1 | 0.606 | 1 | no |
| TG-CCS (workload-level quantile) | intuitive rule | 0.387 / 1.190 | 9 / 1 / 2 | 0.031 | 0.124 | no |
| TG-CCS (workload-level quantile) | model only (no gate, no conformal) | 0.387 / 0.479 | 3 / 9 / 0 | 0.174 | 0.523 | no |
| TG-CCS (workload-level quantile) | learned policy (k-NN) | 0.387 / 0.371 | 4 / 1 / 7 | 0.724 | 1 | no |
| TG-CCS (workload-level quantile) | per-action conformal gate (OpenTwin-style) | 0.387 / 0.372 | 0 / 11 / 1 | 0.606 | 1 | no |

## E. The telemetry gate (comment 1): decisions it changes

| pair | test runs where the decision differs | regret with gate / without (those runs) | collateral harm with / without | futile actions with / without |
|---|---|---|---|---|
| TG-CCS vs TG-CCS without gate | 25/36 | 0.322 / 1.096 | 0.028 / 0.000 | 7 / 0 |
| per-action conformal + gate vs per-action conformal gate (OpenTwin-style) | 0/36 | - | - | - |

Decisions changed by the gate per disturbance: D1_n6_capacity_drop: 7/9; D2_sensor_burst: 0/9; D3_camera_surge_n6: 9/9; D4_camera_surge_radio: 9/9

## F. Coverage of the conformal quantile

runs as units: 32/36 = 0.89 [0.74, 0.97] (target >= 0.90); mean q = 0.000; calibration runs per fold = 60.0  
workloads as units (score = max over repetitions): calibration workloads per fold = 12.0, mean q_w = 0.002, test coverage 8/12 = 0.67 [0.35, 0.90]

## I. RQ4: accuracy of the predicted change (held-out workloads, per run)

| domain | service | n | mean abs. error | bias | under-predicted harm by > 0.1 |
|---|---|---|---|---|---|
| N6 | camera | 180 | 0.117 | -0.039 | 0.23 |
| N6 | control | 180 | 0.000 | +0.000 | 0.00 |
| N6 | sensors | 180 | 0.349 | -0.008 | 0.31 |
| N6 + application | camera | 36 | 0.079 | +0.024 | 0.08 |
| N6 + application | control | 36 | 0.000 | +0.000 | 0.00 |
| N6 + application | sensors | 36 | 0.268 | +0.134 | 0.14 |
| RAN | camera | 72 | 0.103 | -0.028 | 0.15 |
| RAN | control | 72 | 0.000 | +0.000 | 0.00 |
| RAN | sensors | 72 | 0.119 | +0.007 | 0.14 |
| application | camera | 36 | 0.082 | +0.021 | 0.08 |
| application | control | 36 | 0.000 | +0.000 | 0.00 |
| application | sensors | 36 | 0.045 | +0.032 | 0.03 |
| cross-domain | camera | 72 | 0.105 | +0.024 | 0.17 |
| cross-domain | control | 72 | 0.000 | +0.000 | 0.00 |
| cross-domain | sensors | 72 | 0.123 | +0.122 | 0.00 |

Ranking: Kendall tau predicted vs measured cost, mean 0.46 (median 0.48); predicted best = measured best in 0/36 runs.

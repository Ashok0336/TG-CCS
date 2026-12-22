# R4 results

1440 ok rows, 120 complete units, 24 workloads, 12 actions; epsilon=0.3, alpha=0.1, cost scale = ratio, weights {'control': 10.0, 'camera': 3.0, 'sensors': 1.0}; calibration share of non-test workloads 0.33.

## A. No-action state per disturbance (mean violation ratio over workloads and repetitions)

| disturbance | workloads | robot miss | camera late | sensor violation | threatened service (runs) | harm possible |
|---|---|---|---|---|---|---|
| D1_n6_capacity_drop | 6 | 0.000 | 0.490 | 0.007 | {'camera': 26, 'none': 4} | 30/30 |
| D2_sensor_burst | 6 | 0.000 | 0.000 | 0.833 | {'sensors': 25, 'none': 5} | 30/30 |
| D3_camera_surge_n6 | 6 | 0.000 | 0.424 | 0.005 | {'camera': 23, 'none': 7} | 30/30 |
| D4_camera_surge_radio | 6 | 0.000 | 0.470 | 0.004 | {'camera': 28, 'none': 2} | 30/30 |

## B. RQ1: collateral harm on services that were healthy before the action (workload means)

Harm = the healthy service's violation ratio rises by more than 0.10 (noticeable) / more than epsilon (beyond tolerance).

| action | domain | fixes the threatened service (viol. falls by > 0.10) | healthy service harmed > 0.10 | harmed > epsilon |
|---|---|---|---|---|
| realloc_cam | N6 | 9/18 = 0.50 [0.26, 0.74] | 17/25 = 0.68 [0.46, 0.85] | 17/25 = 0.68 [0.46, 0.85] |
| realloc_s_small | N6 | 5/18 = 0.28 [0.10, 0.53] | 1/25 = 0.04 [0.00, 0.20] | 1/25 = 0.04 [0.00, 0.20] |
| realloc_s_large | N6 | 5/18 = 0.28 [0.10, 0.53] | 2/25 = 0.08 [0.01, 0.26] | 2/25 = 0.08 [0.01, 0.26] |
| headdrop_20 | N6 | 9/18 = 0.50 [0.26, 0.74] | 13/25 = 0.52 [0.31, 0.72] | 0/25 = 0.00 [0.00, 0.14] |
| realloc_s_small_headdrop_20 | N6 | 5/18 = 0.28 [0.10, 0.53] | 1/25 = 0.04 [0.00, 0.20] | 0/25 = 0.00 [0.00, 0.14] |
| cam_rate_60 | application | 16/18 = 0.89 [0.65, 0.99] | 0/48 = 0.00 [0.00, 0.07] | 0/48 = 0.00 [0.00, 0.07] |
| ran_mmtc_ul40 | RAN | 4/18 = 0.22 [0.06, 0.48] | 0/48 = 0.00 [0.00, 0.07] | 0/48 = 0.00 [0.00, 0.07] |
| ran_embb_ul60 | RAN | 4/18 = 0.22 [0.06, 0.48] | 7/48 = 0.15 [0.06, 0.28] | 4/48 = 0.08 [0.02, 0.20] |
| ran_mmtc_ul40_cam_rate_60 | cross-domain | 16/18 = 0.89 [0.65, 0.99] | 0/48 = 0.00 [0.00, 0.07] | 0/48 = 0.00 [0.00, 0.07] |
| realloc_cam_cam_rate_60 | N6 + application | 13/18 = 0.72 [0.47, 0.90] | 3/48 = 0.06 [0.01, 0.17] | 3/48 = 0.06 [0.01, 0.17] |
| ran_mmtc_ul40_headdrop_20 | cross-domain | 9/18 = 0.50 [0.26, 0.74] | 0/48 = 0.00 [0.00, 0.07] | 0/48 = 0.00 [0.00, 0.07] |

## C. RQ2: where the threatened service's delay arises and which domain fixes it

| disturbance | threatened | telemetry share RAN / UPF / N6 (mean) | dominant segment (workloads) | best reachable violation per domain: N6 / application / RAN / cross-domain |
|---|---|---|---|---|
| D1_n6_capacity_drop | camera | 0.45 / 0.00 / 0.54 | {'N6': 3, 'RAN': 3} | 0.27 / 0.00 / 0.43 / 0.00 |
| D2_sensor_burst | sensors | 0.10 / 0.00 / 0.90 | {'N6': 6} | 0.00 / 0.33 / 0.84 / 0.05 |
| D3_camera_surge_n6 | camera | 0.53 / 0.00 / 0.47 | {'RAN': 4, 'N6': 2} | 0.31 / 0.00 / 0.41 / 0.00 |
| D4_camera_surge_radio | camera | 0.72 / 0.00 / 0.28 | {'RAN': 6} | 0.23 / 0.00 / 0.35 / 0.00 |

## D. Decision quality, 6-fold workload CV (120 test runs)

Regret/harm use the mean outcome over repetitions; 'safety violation (same run)' is the event Theorem 1 bounds by alpha.

| method | acted | mean regret | regret when acted | regret when not acted | collateral harm | safety violation (mean outcome) | safety violation (same run) [95 % CI] |
|---|---|---|---|---|---|---|---|
| no action | 0.00 | 0.811 | nan | 0.811 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| intuitive rule | 0.85 | 0.807 | 0.945 | 0.026 | 0.446 | 0.642 | 77/120 = 0.64 [0.55, 0.73] |
| model only (no gate, no conformal) | 0.69 | 0.432 | 0.432 | 0.432 | 0.255 | 0.367 | 44/120 = 0.37 [0.28, 0.46] |
| learned policy (k-NN) | 1.00 | 0.234 | 0.234 | nan | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| per-action conformal gate (OpenTwin-style) | 0.69 | 0.186 | 0.076 | 0.432 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| per-action conformal + gate | 0.69 | 0.203 | 0.101 | 0.432 | 0.029 | 0.042 | 5/120 = 0.04 [0.01, 0.09] |
| TG-CCS | 0.57 | 0.287 | 0.122 | 0.503 | 0.029 | 0.042 | 5/120 = 0.04 [0.01, 0.09] |
| TG-CCS (certify top-3) | 0.57 | 0.287 | 0.122 | 0.503 | 0.029 | 0.042 | 5/120 = 0.04 [0.01, 0.09] |
| TG-CCS (certify all) | 0.25 | 0.554 | 0.115 | 0.700 | 0.029 | 0.042 | 5/120 = 0.04 [0.01, 0.09] |
| TG-CCS without gate | 0.00 | 0.811 | nan | 0.811 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS without conformal test | 0.69 | 0.203 | 0.101 | 0.432 | 0.029 | 0.042 | 5/120 = 0.04 [0.01, 0.09] |
| TG-CCS without discard | 0.57 | 0.271 | 0.093 | 0.503 | 0.029 | 0.042 | 5/120 = 0.04 [0.01, 0.09] |
| TG-CCS without application action | 0.25 | 0.748 | 0.890 | 0.700 | 0.087 | 0.125 | 15/120 = 0.12 [0.07, 0.20] |

### Per-service outcome of the chosen action (mean violation; regret = chosen minus cost-optimal action)

| method | robot miss | camera late | sensor violation | robot regret | camera regret | sensor regret | harm possible |
|---|---|---|---|---|---|---|---|
| no action | 0.000 | 0.346 | 0.212 | +0.000 | +0.333 | +0.212 | 1.00 |
| intuitive rule | 0.000 | 0.201 | 0.642 | +0.000 | +0.188 | +0.642 | 1.00 |
| model only (no gate, no conformal) | 0.000 | 0.037 | 0.510 | +0.000 | +0.024 | +0.510 | 1.00 |
| learned policy (k-NN) | 0.000 | 0.110 | 0.003 | +0.000 | +0.097 | +0.003 | 1.00 |
| per-action conformal gate (OpenTwin-style) | 0.000 | 0.010 | 0.144 | +0.000 | -0.003 | +0.144 | 1.00 |
| per-action conformal + gate | 0.000 | 0.019 | 0.185 | +0.000 | +0.006 | +0.185 | 1.00 |
| TG-CCS | 0.000 | 0.080 | 0.186 | +0.000 | +0.067 | +0.185 | 1.00 |
| TG-CCS (certify top-3) | 0.000 | 0.080 | 0.186 | +0.000 | +0.067 | +0.185 | 1.00 |
| TG-CCS (certify all) | 0.000 | 0.224 | 0.221 | +0.000 | +0.211 | +0.220 | 1.00 |
| TG-CCS without gate | 0.000 | 0.346 | 0.212 | +0.000 | +0.333 | +0.212 | 1.00 |
| TG-CCS without conformal test | 0.000 | 0.019 | 0.185 | +0.000 | +0.006 | +0.185 | 1.00 |
| TG-CCS without discard | 0.000 | 0.080 | 0.169 | +0.000 | +0.067 | +0.169 | 1.00 |
| TG-CCS without application action | 0.000 | 0.294 | 0.304 | +0.000 | +0.281 | +0.303 | 1.00 |

### Futile actions (chosen action does not reduce the threatened service's violation by > 0.10)

| method | futile / acted |
|---|---|
| no action | 0/0 |
| intuitive rule | 32/102 |
| model only (no gate, no conformal) | 13/83 |
| learned policy (k-NN) | 31/120 |
| per-action conformal gate (OpenTwin-style) | 13/83 |
| per-action conformal + gate | 13/83 |
| TG-CCS | 8/68 |
| TG-CCS (certify top-3) | 8/68 |
| TG-CCS (certify all) | 0/30 |
| TG-CCS without gate | 0/0 |
| TG-CCS without conformal test | 13/83 |
| TG-CCS without discard | 8/68 |
| TG-CCS without application action | 5/30 |

### TG-CCS vs each method, workloads as units (Wilcoxon signed-rank on per-workload mean regret)

| method | workloads where TG-CCS regret is lower / equal / higher | p (two-sided) |
|---|---|---|
| no action | 14 / 9 / 1 | 0.0011 |
| intuitive rule | 13 / 3 / 8 | 0.0764 |
| model only (no gate, no conformal) | 6 / 15 / 3 | 0.332 |
| learned policy (k-NN) | 5 / 3 / 16 | 0.0974 |
| per-action conformal gate (OpenTwin-style) | 0 / 20 / 4 | 0.167 |
| per-action conformal + gate | 0 / 21 / 3 | 0.283 |
| TG-CCS (certify top-3) | 0 / 24 / 0 | identical |
| TG-CCS (certify all) | 8 / 15 / 1 | 0.0367 |
| TG-CCS without gate | 14 / 9 / 1 | 0.0011 |
| TG-CCS without conformal test | 0 / 21 / 3 | 0.283 |
| TG-CCS without discard | 0 / 22 / 2 | 0.458 |
| TG-CCS without application action | 10 / 13 / 1 | 0.0108 |

## E. The telemetry gate (comment 1): decisions it changes

| pair | test runs where the decision differs | regret with gate / without (those runs) | collateral harm with / without | futile actions with / without |
|---|---|---|---|---|
| TG-CCS vs TG-CCS without gate | 68/120 | 0.122 / 1.047 | 0.051 / 0.000 | 8 / 0 |
| per-action conformal + gate vs per-action conformal gate (OpenTwin-style) | 5/120 | 0.420 / 0.004 | 0.693 / 0.000 | 0 / 0 |

Decisions changed by the gate per disturbance: D1_n6_capacity_drop: 21/30; D2_sensor_burst: 10/30; D3_camera_surge_n6: 13/30; D4_camera_surge_radio: 24/30

## F. Coverage of the conformal quantile

runs as units: 112/120 = 0.93 [0.87, 0.97] (target >= 0.90); mean q = 0.166; calibration runs per fold = 35.0  
workloads as units (score = max over repetitions): calibration workloads per fold = 7.0, mean q_w = inf, test coverage 24/24 = 1.00 [0.86, 1.00]

## G. Tolerance epsilon x risk level alpha (6-fold CV)

| epsilon | alpha | q | coverage | method | regret | acted | violation (mean) | violation (same run) |
|---|---|---|---|---|---|---|---|---|
| 0.1 | 0.05 | 0.168 | 0.94 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.1 | 0.05 | 0.168 | 0.94 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.1 | 0.05 | 0.168 | 0.94 | per-action conformal gate (OpenTwin-style) | 0.169 | 0.69 | 0.000 | 0.000 |
| 0.1 | 0.05 | 0.168 | 0.94 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.1 | 0.05 | 0.168 | 0.94 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.1 | 0.1 | 0.166 | 0.93 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.1 | 0.1 | 0.166 | 0.93 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.1 | 0.1 | 0.166 | 0.93 | per-action conformal gate (OpenTwin-style) | 0.169 | 0.69 | 0.000 | 0.000 |
| 0.1 | 0.1 | 0.166 | 0.93 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.1 | 0.1 | 0.166 | 0.93 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.1 | 0.2 | 0.000 | 0.90 | TG-CCS | 0.203 | 0.69 | 0.042 | 0.042 |
| 0.1 | 0.2 | 0.000 | 0.90 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.1 | 0.2 | 0.000 | 0.90 | per-action conformal gate (OpenTwin-style) | 0.169 | 0.69 | 0.000 | 0.000 |
| 0.1 | 0.2 | 0.000 | 0.90 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.1 | 0.2 | 0.000 | 0.90 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.2 | 0.05 | 0.168 | 0.94 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.2 | 0.05 | 0.168 | 0.94 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.2 | 0.05 | 0.168 | 0.94 | per-action conformal gate (OpenTwin-style) | 0.177 | 0.69 | 0.000 | 0.000 |
| 0.2 | 0.05 | 0.168 | 0.94 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.2 | 0.05 | 0.168 | 0.94 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.2 | 0.1 | 0.166 | 0.93 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.2 | 0.1 | 0.166 | 0.93 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.2 | 0.1 | 0.166 | 0.93 | per-action conformal gate (OpenTwin-style) | 0.186 | 0.69 | 0.000 | 0.000 |
| 0.2 | 0.1 | 0.166 | 0.93 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.2 | 0.1 | 0.166 | 0.93 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.2 | 0.2 | 0.000 | 0.90 | TG-CCS | 0.203 | 0.69 | 0.042 | 0.042 |
| 0.2 | 0.2 | 0.000 | 0.90 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.2 | 0.2 | 0.000 | 0.90 | per-action conformal gate (OpenTwin-style) | 0.186 | 0.69 | 0.000 | 0.000 |
| 0.2 | 0.2 | 0.000 | 0.90 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.2 | 0.2 | 0.000 | 0.90 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.3 | 0.05 | 0.168 | 0.94 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.3 | 0.05 | 0.168 | 0.94 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.3 | 0.05 | 0.168 | 0.94 | per-action conformal gate (OpenTwin-style) | 0.177 | 0.69 | 0.000 | 0.000 |
| 0.3 | 0.05 | 0.168 | 0.94 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.3 | 0.05 | 0.168 | 0.94 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.3 | 0.1 | 0.166 | 0.93 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.3 | 0.1 | 0.166 | 0.93 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.3 | 0.1 | 0.166 | 0.93 | per-action conformal gate (OpenTwin-style) | 0.186 | 0.69 | 0.000 | 0.000 |
| 0.3 | 0.1 | 0.166 | 0.93 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.3 | 0.1 | 0.166 | 0.93 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.3 | 0.2 | 0.000 | 0.90 | TG-CCS | 0.203 | 0.69 | 0.042 | 0.042 |
| 0.3 | 0.2 | 0.000 | 0.90 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.3 | 0.2 | 0.000 | 0.90 | per-action conformal gate (OpenTwin-style) | 0.186 | 0.69 | 0.000 | 0.000 |
| 0.3 | 0.2 | 0.000 | 0.90 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.3 | 0.2 | 0.000 | 0.90 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.4 | 0.05 | 0.168 | 0.94 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.4 | 0.05 | 0.168 | 0.94 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.4 | 0.05 | 0.168 | 0.94 | per-action conformal gate (OpenTwin-style) | 0.186 | 0.69 | 0.000 | 0.000 |
| 0.4 | 0.05 | 0.168 | 0.94 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.4 | 0.05 | 0.168 | 0.94 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.4 | 0.1 | 0.166 | 0.93 | TG-CCS | 0.287 | 0.57 | 0.042 | 0.042 |
| 0.4 | 0.1 | 0.166 | 0.93 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.4 | 0.1 | 0.166 | 0.93 | per-action conformal gate (OpenTwin-style) | 0.186 | 0.69 | 0.000 | 0.000 |
| 0.4 | 0.1 | 0.166 | 0.93 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.4 | 0.1 | 0.166 | 0.93 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |
| 0.4 | 0.2 | 0.000 | 0.90 | TG-CCS | 0.203 | 0.69 | 0.042 | 0.042 |
| 0.4 | 0.2 | 0.000 | 0.90 | model only (no gate, no conformal) | 0.432 | 0.69 | 0.367 | 0.367 |
| 0.4 | 0.2 | 0.000 | 0.90 | per-action conformal gate (OpenTwin-style) | 0.186 | 0.69 | 0.000 | 0.000 |
| 0.4 | 0.2 | 0.000 | 0.90 | intuitive rule | 0.807 | 0.85 | 0.642 | 0.642 |
| 0.4 | 0.2 | 0.000 | 0.90 | learned policy (k-NN) | 0.234 | 1.00 | 0.000 | 0.000 |

Settings (of 12) with same-run violation <= alpha: TG-CCS: 12; model only (no gate, no conformal): 0; per-action conformal gate (OpenTwin-style): 12; intuitive rule: 0; learned policy (k-NN): 12

## H. Degraded predictors (epsilon 0.3, alpha 0.1)

| predictor | method | regret | violation (mean) | violation (same run) | acted |
|---|---|---|---|---|---|
| fitted (reference) | TG-CCS | 0.287 | 0.042 | 0.042 | 0.57 |
| fitted (reference) | model only (no gate, no conformal) | 0.432 | 0.367 | 0.367 | 0.69 |
| fitted (reference) | per-action conformal gate (OpenTwin-style) | 0.186 | 0.000 | 0.000 | 0.69 |
| fitted (reference) | intuitive rule | 0.807 | 0.642 | 0.642 | 0.85 |
| capacity over-estimated 30% (eta=1.3) | TG-CCS | 0.833 | 0.042 | 0.042 | 0.17 |
| capacity over-estimated 30% (eta=1.3) | model only (no gate, no conformal) | 0.833 | 0.042 | 0.042 | 0.17 |
| capacity over-estimated 30% (eta=1.3) | per-action conformal gate (OpenTwin-style) | 0.792 | 0.000 | 0.000 | 0.17 |
| capacity over-estimated 30% (eta=1.3) | intuitive rule | 0.807 | 0.642 | 0.642 | 0.85 |
| capacity under-estimated 30% (eta=0.7) | TG-CCS | 0.244 | 0.000 | 0.000 | 0.85 |
| capacity under-estimated 30% (eta=0.7) | model only (no gate, no conformal) | 0.244 | 0.000 | 0.000 | 0.85 |
| capacity under-estimated 30% (eta=0.7) | per-action conformal gate (OpenTwin-style) | 0.244 | 0.000 | 0.000 | 0.85 |
| capacity under-estimated 30% (eta=0.7) | intuitive rule | 0.807 | 0.642 | 0.642 | 0.85 |
| camera delay outside N6 ignored (d_v0=0) | TG-CCS | 0.745 | 0.000 | 0.000 | 0.12 |
| camera delay outside N6 ignored (d_v0=0) | model only (no gate, no conformal) | 0.767 | 0.042 | 0.042 | 0.25 |
| camera delay outside N6 ignored (d_v0=0) | per-action conformal gate (OpenTwin-style) | 0.726 | 0.000 | 0.000 | 0.25 |
| camera delay outside N6 ignored (d_v0=0) | intuitive rule | 0.807 | 0.642 | 0.642 | 0.85 |
| camera delay outside N6 doubled (d_v0=0.06) | TG-CCS | 0.840 | 0.000 | 0.000 | 0.85 |
| camera delay outside N6 doubled (d_v0=0.06) | model only (no gate, no conformal) | 0.890 | 0.000 | 0.000 | 0.85 |
| camera delay outside N6 doubled (d_v0=0.06) | per-action conformal gate (OpenTwin-style) | 0.880 | 0.000 | 0.000 | 0.85 |
| camera delay outside N6 doubled (d_v0=0.06) | intuitive rule | 0.807 | 0.642 | 0.642 | 0.85 |
| RAN: camera side effect ignored | TG-CCS | 0.381 | 0.042 | 0.042 | 0.38 |
| RAN: camera side effect ignored | model only (no gate, no conformal) | 0.465 | 0.400 | 0.400 | 0.69 |
| RAN: camera side effect ignored | per-action conformal gate (OpenTwin-style) | 0.291 | 0.000 | 0.000 | 0.46 |
| RAN: camera side effect ignored | intuitive rule | 0.807 | 0.642 | 0.642 | 0.85 |
| RAN: effects 50% too optimistic | TG-CCS | 0.412 | 0.125 | 0.117 | 0.48 |
| RAN: effects 50% too optimistic | model only (no gate, no conformal) | 0.401 | 0.333 | 0.333 | 0.69 |
| RAN: effects 50% too optimistic | per-action conformal gate (OpenTwin-style) | 0.278 | 0.042 | 0.042 | 0.69 |
| RAN: effects 50% too optimistic | intuitive rule | 0.807 | 0.642 | 0.642 | 0.85 |

## I. RQ4: accuracy of the predicted change (held-out workloads, per run)

| domain | service | n | mean abs. error | bias | under-predicted harm by > 0.1 |
|---|---|---|---|---|---|
| N6 | camera | 600 | 0.105 | -0.045 | 0.24 |
| N6 | control | 600 | 0.000 | +0.000 | 0.00 |
| N6 | sensors | 600 | 0.304 | -0.061 | 0.31 |
| N6 + application | camera | 120 | 0.098 | -0.000 | 0.21 |
| N6 + application | control | 120 | 0.000 | +0.000 | 0.00 |
| N6 + application | sensors | 120 | 0.223 | +0.027 | 0.08 |
| RAN | camera | 240 | 0.058 | +0.013 | 0.07 |
| RAN | control | 240 | 0.000 | +0.000 | 0.00 |
| RAN | sensors | 240 | 0.076 | -0.005 | 0.10 |
| application | camera | 120 | 0.098 | -0.000 | 0.21 |
| application | control | 120 | 0.000 | +0.000 | 0.00 |
| application | sensors | 120 | 0.127 | +0.127 | 0.00 |
| cross-domain | camera | 240 | 0.084 | +0.011 | 0.15 |
| cross-domain | control | 240 | 0.000 | +0.000 | 0.00 |
| cross-domain | sensors | 240 | 0.139 | +0.111 | 0.08 |

Ranking: Kendall tau predicted vs measured cost, mean 0.54 (median 0.57); predicted best = measured best in 20/120 runs.

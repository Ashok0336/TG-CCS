# R4 results

1440 ok rows, 120 complete units, 24 workloads, 12 actions; epsilon=0.3, alpha=0.1, cost scale = ratio, weights {'control': 10.0, 'camera': 3.0, 'sensors': 1.0}; calibration share of non-test workloads 0.50.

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
| model only (no gate, no conformal) | 0.72 | 0.351 | 0.306 | 0.469 | 0.139 | 0.200 | 24/120 = 0.20 [0.13, 0.28] |
| learned policy (k-NN) | 1.00 | 0.255 | 0.255 | nan | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| per-action conformal gate (OpenTwin-style) | 0.72 | 0.218 | 0.122 | 0.469 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| per-action conformal + gate | 0.72 | 0.218 | 0.122 | 0.469 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS | 0.37 | 0.563 | 0.194 | 0.777 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS (certify top-3) | 0.37 | 0.563 | 0.194 | 0.777 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS (certify all) | 0.16 | 0.720 | 0.246 | 0.809 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS without gate | 0.16 | 0.720 | 0.246 | 0.809 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS without conformal test | 0.72 | 0.218 | 0.122 | 0.469 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS without discard | 0.37 | 0.563 | 0.194 | 0.777 | 0.000 | 0.000 | 0/120 = 0.00 [0.00, 0.03] |
| TG-CCS without application action | 0.16 | 0.769 | 0.558 | 0.809 | 0.029 | 0.042 | 5/120 = 0.04 [0.01, 0.09] |

### Per-service outcome of the chosen action (mean violation; regret = chosen minus cost-optimal action)

| method | robot miss | camera late | sensor violation | robot regret | camera regret | sensor regret | harm possible |
|---|---|---|---|---|---|---|---|
| no action | 0.000 | 0.346 | 0.212 | +0.000 | +0.333 | +0.212 | 1.00 |
| intuitive rule | 0.000 | 0.201 | 0.642 | +0.000 | +0.188 | +0.642 | 1.00 |
| model only (no gate, no conformal) | 0.000 | 0.015 | 0.344 | +0.000 | +0.002 | +0.344 | 1.00 |
| learned policy (k-NN) | 0.000 | 0.110 | 0.003 | +0.000 | +0.097 | +0.003 | 1.00 |
| per-action conformal gate (OpenTwin-style) | 0.000 | 0.004 | 0.144 | +0.000 | -0.009 | +0.144 | 1.00 |
| per-action conformal + gate | 0.000 | 0.004 | 0.144 | +0.000 | -0.009 | +0.144 | 1.00 |
| TG-CCS | 0.000 | 0.164 | 0.211 | +0.000 | +0.151 | +0.211 | 1.00 |
| TG-CCS (certify top-3) | 0.000 | 0.164 | 0.211 | +0.000 | +0.151 | +0.211 | 1.00 |
| TG-CCS (certify all) | 0.000 | 0.266 | 0.212 | +0.000 | +0.253 | +0.212 | 1.00 |
| TG-CCS without gate | 0.000 | 0.266 | 0.212 | +0.000 | +0.253 | +0.212 | 1.00 |
| TG-CCS without conformal test | 0.000 | 0.004 | 0.144 | +0.000 | -0.009 | +0.144 | 1.00 |
| TG-CCS without discard | 0.000 | 0.164 | 0.211 | +0.000 | +0.151 | +0.211 | 1.00 |
| TG-CCS without application action | 0.000 | 0.318 | 0.253 | +0.000 | +0.305 | +0.253 | 1.00 |

### Futile actions (chosen action does not reduce the threatened service's violation by > 0.10)

| method | futile / acted |
|---|---|
| no action | 0/0 |
| intuitive rule | 32/102 |
| model only (no gate, no conformal) | 17/87 |
| learned policy (k-NN) | 33/120 |
| per-action conformal gate (OpenTwin-style) | 17/87 |
| per-action conformal + gate | 17/87 |
| TG-CCS | 9/44 |
| TG-CCS (certify top-3) | 9/44 |
| TG-CCS (certify all) | 4/19 |
| TG-CCS without gate | 4/19 |
| TG-CCS without conformal test | 17/87 |
| TG-CCS without discard | 9/44 |
| TG-CCS without application action | 9/19 |

### TG-CCS vs each method, workloads as units (Wilcoxon signed-rank on per-workload mean regret)

| method | workloads where TG-CCS regret is lower / equal / higher | p (two-sided) |
|---|---|---|
| no action | 8 / 14 / 2 | 0.0767 |
| intuitive rule | 13 / 2 / 9 | 0.466 |
| model only (no gate, no conformal) | 4 / 11 / 9 | 0.165 |
| learned policy (k-NN) | 5 / 0 / 19 | 0.0164 |
| per-action conformal gate (OpenTwin-style) | 0 / 15 / 9 | 0.00809 |
| per-action conformal + gate | 0 / 15 / 9 | 0.00809 |
| TG-CCS (certify top-3) | 0 / 24 / 0 | identical |
| TG-CCS (certify all) | 5 / 18 / 1 | 0.19 |
| TG-CCS without gate | 5 / 18 / 1 | 0.19 |
| TG-CCS without conformal test | 0 / 15 / 9 | 0.00809 |
| TG-CCS without discard | 0 / 24 / 0 | identical |
| TG-CCS without application action | 7 / 15 / 2 | 0.133 |

## E. The telemetry gate (comment 1): decisions it changes

| pair | test runs where the decision differs | regret with gate / without (those runs) | collateral harm with / without | futile actions with / without |
|---|---|---|---|---|
| TG-CCS vs TG-CCS without gate | 25/120 | 0.155 / 0.905 | 0.000 / 0.000 | 5 / 0 |
| per-action conformal + gate vs per-action conformal gate (OpenTwin-style) | 0/120 | - | - | - |

Decisions changed by the gate per disturbance: D1_n6_capacity_drop: 16/30; D2_sensor_burst: 0/30; D3_camera_surge_n6: 0/30; D4_camera_surge_radio: 9/30

## F. Coverage of the conformal quantile

runs as units: 114/120 = 0.95 [0.89, 0.98] (target >= 0.90); mean q = 0.493; calibration runs per fold = 50.0  
workloads as units (score = max over repetitions): calibration workloads per fold = 10.0, mean q_w = 0.501, test coverage 23/24 = 0.96 [0.79, 1.00]

## I. RQ4: accuracy of the predicted change (held-out workloads, per run)

| domain | service | n | mean abs. error | bias | under-predicted harm by > 0.1 |
|---|---|---|---|---|---|
| N6 | camera | 600 | 0.121 | -0.046 | 0.23 |
| N6 | control | 600 | 0.000 | +0.000 | 0.00 |
| N6 | sensors | 600 | 0.304 | -0.061 | 0.31 |
| N6 + application | camera | 120 | 0.128 | -0.021 | 0.23 |
| N6 + application | control | 120 | 0.000 | +0.000 | 0.00 |
| N6 + application | sensors | 120 | 0.223 | +0.027 | 0.08 |
| RAN | camera | 240 | 0.058 | +0.011 | 0.07 |
| RAN | control | 240 | 0.000 | +0.000 | 0.00 |
| RAN | sensors | 240 | 0.076 | -0.008 | 0.10 |
| application | camera | 120 | 0.128 | -0.021 | 0.23 |
| application | control | 120 | 0.000 | +0.000 | 0.00 |
| application | sensors | 120 | 0.127 | +0.127 | 0.00 |
| cross-domain | camera | 240 | 0.102 | +0.013 | 0.15 |
| cross-domain | control | 240 | 0.000 | -0.000 | 0.00 |
| cross-domain | sensors | 240 | 0.139 | +0.111 | 0.08 |

Ranking: Kendall tau predicted vs measured cost, mean 0.52 (median 0.57); predicted best = measured best in 15/120 runs.

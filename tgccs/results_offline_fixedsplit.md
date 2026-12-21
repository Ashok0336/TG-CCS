# TG-CCS offline evaluation

decisions use the observed state of each test run; regret/harm/violation use the mean over repetitions outcome  
control outcome vs N6 action (permutation p-values, all workloads): {'control_miss': 0.1634182908545727, 'breaches': 0.6391804097951025}  
actions (9): none, realloc_s_small, realloc_s_large, headdrop_5, headdrop_20, headdrop_100, realloc_s_small_headdrop_20, tighten_camera, tighten_camera_realloc_s_large  
alpha=0.1, epsilon={'control': 0.3, 'camera': 0.3, 'sensors': 0.3}, weights={'control': 10.0, 'camera': 3.0, 'sensors': 1.0}, gamma=0.5  
units: {'train': 40, 'calibration': 20, 'test': 30}; calibration units n=20; conformal quantile q=0.011; empirical test coverage P[S<=q]=1.000 (target >= 0.90)  
eta={0: 1.0, 1: 1.0, 3: 1.0}; camera d_v0=0.020 s, scale=0.002 s; scales={'control': 1.0, 'camera': 1.0, 'sensors': 1.0}  
test coverage with 95 % Clopper-Pearson interval (runs as units): 30/30 = 1.000 [0.884, 1.000]  
workloads as units (score = max over repetitions): calibration workloads n=4.0, q=inf, test coverage 6/6 = 1.000 [0.541, 1.000]  
per-method conformal quantile / test coverage: TG-CCS: q=0.011, cov=1.00; TG-CCS (certify top-3): q=0.022, cov=1.00; TG-CCS (certify all): q=0.022, cov=1.00; TG-CCS without gate: q=0.011, cov=1.00; TG-CCS without pruning: q=0.011, cov=1.00; TG-CCS without discard: q=0.000, cov=1.00; TG-CCS without application action: q=0.011, cov=1.00

Workload split: **train**: cam10_s25_p18, cam10_s25_p26, cam10_s75_p18, cam10_s75_p26, cam18_s25_p18, cam18_s25_p26, cam18_s75_p18, cam18_s75_p26; **calibration**: cam10_s50_p18, cam10_s50_p26, cam18_s50_p18, cam18_s50_p26; **test**: cam10_s25_p22, cam10_s50_p22, cam10_s75_p22, cam18_s25_p22, cam18_s50_p22, cam18_s75_p22

| method | mean regret | regret vs best safe action | mean collateral harm | safety-violation rate [95 % CI] | acted | mean J |
|---|---|---|---|---|---|---|
| no action | 0.994 | 0.994 | 0.000 | 0.000 [0.000, 0.116] | 0.00 | 9.075 |
| intuitive rule | 0.628 | 0.628 | 0.000 | 0.000 [0.000, 0.116] | 0.37 | 8.708 |
| intuitive rule (with RAN grant) | 0.628 | 0.628 | 0.000 | 0.000 [0.000, 0.116] | 0.37 | 8.708 |
| model only (no gate, no conformal, no pruning) | 0.099 | 0.099 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.179 |
| learned policy (k-NN) | 0.121 | 0.121 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.201 |
| per-action conformal gate (OpenTwin-style) | 0.099 | 0.099 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.179 |
| per-action conformal + gate + pruning | 0.090 | 0.090 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.170 |
| TG-CCS | 0.090 | 0.090 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.170 |
| TG-CCS (certify top-3) | 0.090 | 0.090 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.170 |
| TG-CCS (certify all) | 0.090 | 0.090 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.170 |
| TG-CCS without gate | 0.090 | 0.090 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.170 |
| TG-CCS without conformal test | 0.090 | 0.090 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.170 |
| TG-CCS without pruning | 0.099 | 0.099 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.179 |
| TG-CCS without discard | 0.000 | 0.000 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.080 |
| TG-CCS without application action | 0.090 | 0.090 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 8.170 |

## TG-CCS decisions on test units

| workload | rep | threatened | TG-CCS | rule |
|---|---|---|---|---|
| cam10_s25_p22 | 1 | control | headdrop_5 | none |
| cam10_s25_p22 | 2 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p22 | 3 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p22 | 4 | control | headdrop_5 | none |
| cam10_s25_p22 | 5 | sensors | realloc_s_small | realloc_s_large |
| cam10_s50_p22 | 1 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 2 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 3 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 4 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 5 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p22 | 1 | control | realloc_s_large | none |
| cam10_s75_p22 | 2 | control | realloc_s_large | none |
| cam10_s75_p22 | 3 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p22 | 4 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p22 | 5 | sensors | realloc_s_large | realloc_s_large |
| cam18_s25_p22 | 1 | camera | headdrop_5 | none |
| cam18_s25_p22 | 2 | camera | headdrop_5 | none |
| cam18_s25_p22 | 3 | control | headdrop_5 | none |
| cam18_s25_p22 | 4 | camera | headdrop_5 | none |
| cam18_s25_p22 | 5 | control | headdrop_5 | none |
| cam18_s50_p22 | 1 | camera | realloc_s_large | none |
| cam18_s50_p22 | 2 | camera | realloc_s_large | none |
| cam18_s50_p22 | 3 | camera | realloc_s_large | none |
| cam18_s50_p22 | 4 | camera | realloc_s_large | none |
| cam18_s50_p22 | 5 | camera | realloc_s_large | none |
| cam18_s75_p22 | 1 | camera | realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 2 | control | realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 3 | camera | realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 4 | camera | realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 5 | camera | realloc_s_small_headdrop_20 | none |

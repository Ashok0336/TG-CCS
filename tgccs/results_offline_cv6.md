# TG-CCS offline evaluation

decisions use the observed state of each test run; regret/harm/violation use the mean over repetitions, 6-fold workload cross-validation outcome  
control outcome vs N6 action (permutation p-values, all workloads): {'control_miss': 0.1634182908545727, 'breaches': 0.6391804097951025}  
actions (9): none, realloc_s_small, realloc_s_large, headdrop_5, headdrop_20, headdrop_100, realloc_s_small_headdrop_20, tighten_camera, tighten_camera_realloc_s_large  
alpha=0.1, epsilon={'control': 0.3, 'camera': 0.3, 'sensors': 0.3}, weights={'control': 10.0, 'camera': 3.0, 'sensors': 1.0}, gamma=0.5  
units: {'train': 300, 'calibration': 150, 'test': 90}; calibration units n=25.0; conformal quantile q=0.115; empirical test coverage P[S<=q]=0.978 (target >= 0.90)  
eta={0: 1.0, 1: 1.0, 3: 1.0}; camera d_v0=0.020 s, scale=0.002 s; scales={'control': 1.0, 'camera': 1.0, 'sensors': 1.0}  
test coverage with 95 % Clopper-Pearson interval (runs as units): 88/90 = 0.978 [0.922, 0.997]  
workloads as units (score = max over repetitions): calibration workloads n=5.0, q=inf, test coverage 18/18 = 1.000 [0.815, 1.000]  
per-method conformal quantile / test coverage: TG-CCS: q=0.115, cov=0.98; TG-CCS (certify top-3): q=0.122, cov=0.93; TG-CCS (certify all): q=0.295, cov=0.88; TG-CCS without gate: q=0.115, cov=0.98; TG-CCS without pruning: q=0.119, cov=0.97; TG-CCS without discard: q=0.161, cov=0.98; TG-CCS without application action: q=0.115, cov=0.98

Workload split: **folds**: test=cam10_s75_p22,cam18_s50_p18,cam18_s75_p26, test=cam10_s50_p18,cam10_s50_p26,cam18_s50_p22, test=cam10_s25_p22,cam18_s25_p18,cam18_s75_p22, test=cam10_s75_p18,cam10_s75_p26,cam18_s25_p26, test=cam10_s25_p18,cam10_s50_p22,cam18_s50_p26, test=cam10_s25_p26,cam18_s25_p22,cam18_s75_p18

| method | mean regret | regret vs best safe action | mean collateral harm | safety-violation rate [95 % CI] | acted | mean J |
|---|---|---|---|---|---|---|
| no action | 0.958 | 0.958 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 9.151 |
| intuitive rule | 0.551 | 0.551 | 0.011 | 0.033 [0.007, 0.094] | 0.49 | 8.744 |
| intuitive rule (with RAN grant) | 0.551 | 0.551 | 0.011 | 0.033 [0.007, 0.094] | 0.49 | 8.744 |
| model only (no gate, no conformal, no pruning) | 0.101 | 0.101 | 0.000 | 0.000 [0.000, 0.040] | 1.00 | 8.294 |
| learned policy (k-NN) | 0.410 | 0.410 | 0.074 | 0.111 [0.055, 0.195] | 0.91 | 8.603 |
| per-action conformal gate (OpenTwin-style) | 0.097 | 0.097 | 0.000 | 0.000 [0.000, 0.040] | 1.00 | 8.290 |
| per-action conformal + gate + pruning | 0.087 | 0.087 | 0.000 | 0.000 [0.000, 0.040] | 0.98 | 8.280 |
| TG-CCS | 0.222 | 0.222 | 0.000 | 0.000 [0.000, 0.040] | 0.81 | 8.414 |
| TG-CCS (certify top-3) | 0.222 | 0.222 | 0.000 | 0.000 [0.000, 0.040] | 0.81 | 8.414 |
| TG-CCS (certify all) | 0.545 | 0.545 | 0.000 | 0.000 [0.000, 0.040] | 0.48 | 8.737 |
| TG-CCS without gate | 0.222 | 0.222 | 0.000 | 0.000 [0.000, 0.040] | 0.81 | 8.414 |
| TG-CCS without conformal test | 0.088 | 0.088 | 0.000 | 0.000 [0.000, 0.040] | 0.98 | 8.280 |
| TG-CCS without pruning | 0.232 | 0.232 | 0.000 | 0.000 [0.000, 0.040] | 0.83 | 8.425 |
| TG-CCS without discard | 0.430 | 0.430 | 0.000 | 0.000 [0.000, 0.040] | 0.53 | 8.623 |
| TG-CCS without application action | 0.222 | 0.222 | 0.000 | 0.000 [0.000, 0.040] | 0.81 | 8.414 |

## TG-CCS decisions on test units

| workload | rep | threatened | TG-CCS | rule |
|---|---|---|---|---|
| cam10_s75_p22 | 1 | control | realloc_s_large | none |
| cam10_s75_p22 | 2 | control | realloc_s_large | none |
| cam10_s75_p22 | 3 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p22 | 4 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p22 | 5 | sensors | realloc_s_large | realloc_s_large |
| cam18_s50_p18 | 1 | camera | realloc_s_large | none |
| cam18_s50_p18 | 2 | camera | realloc_s_large | none |
| cam18_s50_p18 | 3 | camera | realloc_s_large | none |
| cam18_s50_p18 | 4 | camera | realloc_s_large | none |
| cam18_s50_p18 | 5 | camera | realloc_s_large | none |
| cam18_s75_p26 | 1 | sensors | none | realloc_s_large |
| cam18_s75_p26 | 2 | sensors | headdrop_5 | realloc_s_large |
| cam18_s75_p26 | 3 | control | headdrop_5 | none |
| cam18_s75_p26 | 4 | sensors | none | realloc_s_large |
| cam18_s75_p26 | 5 | control | headdrop_5 | none |
| cam10_s50_p18 | 1 | control | realloc_s_small_headdrop_20 | none |
| cam10_s50_p18 | 2 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p18 | 3 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p18 | 4 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p18 | 5 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p26 | 1 | control | realloc_s_large | none |
| cam10_s50_p26 | 2 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p26 | 3 | control | realloc_s_large | none |
| cam10_s50_p26 | 4 | control | realloc_s_large | none |
| cam10_s50_p26 | 5 | control | realloc_s_large | none |
| cam18_s50_p22 | 1 | camera | realloc_s_large | none |
| cam18_s50_p22 | 2 | camera | realloc_s_large | none |
| cam18_s50_p22 | 3 | camera | realloc_s_large | none |
| cam18_s50_p22 | 4 | camera | realloc_s_large | none |
| cam18_s50_p22 | 5 | camera | realloc_s_large | none |
| cam10_s25_p22 | 1 | control | none | none |
| cam10_s25_p22 | 2 | sensors | none | realloc_s_large |
| cam10_s25_p22 | 3 | sensors | none | realloc_s_large |
| cam10_s25_p22 | 4 | control | none | none |
| cam10_s25_p22 | 5 | sensors | none | realloc_s_large |
| cam18_s25_p18 | 1 | camera | none | none |
| cam18_s25_p18 | 2 | camera | none | none |
| cam18_s25_p18 | 3 | camera | none | none |
| cam18_s25_p18 | 4 | camera | none | none |
| cam18_s25_p18 | 5 | camera | none | none |
| cam18_s75_p22 | 1 | camera | none | none |
| cam18_s75_p22 | 2 | control | none | none |
| cam18_s75_p22 | 3 | camera | none | none |
| cam18_s75_p22 | 4 | camera | none | none |
| cam18_s75_p22 | 5 | camera | none | none |
| cam10_s75_p18 | 1 | sensors | realloc_s_small_headdrop_20 | realloc_s_large |
| cam10_s75_p18 | 2 | sensors | realloc_s_small_headdrop_20 | realloc_s_large |
| cam10_s75_p18 | 3 | sensors | realloc_s_small_headdrop_20 | realloc_s_large |
| cam10_s75_p18 | 4 | sensors | realloc_s_small_headdrop_20 | realloc_s_large |
| cam10_s75_p18 | 5 | control | realloc_s_small_headdrop_20 | none |
| cam10_s75_p26 | 1 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p26 | 2 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p26 | 3 | control | realloc_s_large | none |
| cam10_s75_p26 | 4 | sensors | realloc_s_large | realloc_s_large |
| cam10_s75_p26 | 5 | sensors | realloc_s_large | realloc_s_large |
| cam18_s25_p26 | 1 | sensors | realloc_s_small | realloc_s_large |
| cam18_s25_p26 | 2 | sensors | realloc_s_small | realloc_s_large |
| cam18_s25_p26 | 3 | control | headdrop_5 | none |
| cam18_s25_p26 | 4 | sensors | realloc_s_small | realloc_s_large |
| cam18_s25_p26 | 5 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p18 | 1 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p18 | 2 | control | headdrop_5 | none |
| cam10_s25_p18 | 3 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p18 | 4 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p18 | 5 | sensors | realloc_s_small | realloc_s_large |
| cam10_s50_p22 | 1 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 2 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 3 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 4 | sensors | realloc_s_large | realloc_s_large |
| cam10_s50_p22 | 5 | sensors | realloc_s_large | realloc_s_large |
| cam18_s50_p26 | 1 | sensors | headdrop_5 | realloc_s_large |
| cam18_s50_p26 | 2 | control | headdrop_5 | none |
| cam18_s50_p26 | 3 | sensors | headdrop_5 | realloc_s_large |
| cam18_s50_p26 | 4 | sensors | headdrop_5 | realloc_s_large |
| cam18_s50_p26 | 5 | sensors | headdrop_5 | realloc_s_large |
| cam10_s25_p26 | 1 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p26 | 2 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p26 | 3 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p26 | 4 | sensors | realloc_s_small | realloc_s_large |
| cam10_s25_p26 | 5 | sensors | realloc_s_small | realloc_s_large |
| cam18_s25_p22 | 1 | camera | headdrop_5 | none |
| cam18_s25_p22 | 2 | camera | headdrop_5 | none |
| cam18_s25_p22 | 3 | control | headdrop_5 | none |
| cam18_s25_p22 | 4 | camera | headdrop_5 | none |
| cam18_s25_p22 | 5 | control | headdrop_5 | none |
| cam18_s75_p18 | 1 | camera | tighten_camera_realloc_s_large | none |
| cam18_s75_p18 | 2 | camera | tighten_camera_realloc_s_large | none |
| cam18_s75_p18 | 3 | camera | tighten_camera_realloc_s_large | none |
| cam18_s75_p18 | 4 | camera | tighten_camera_realloc_s_large | none |
| cam18_s75_p18 | 5 | camera | tighten_camera_realloc_s_large | none |

# TG-CCS offline evaluation

decisions use the observed state of each test run; regret/harm/violation use the mean over repetitions, 6-fold workload cross-validation outcome  
control outcome vs N6 action (permutation p-values, all workloads): {'control_miss': 0.6541729135432284, 'breaches': 0.7701149425287356}  
actions (19): none, realloc_s_small, realloc_s_large, headdrop_5, headdrop_20, headdrop_100, realloc_s_small_headdrop_20, tighten_camera, tighten_camera_realloc_s_large, cam_rate_60, cam_rate_60_headdrop_20, ran_ctrl_grant, ran_cam_ul40, ran_ctrl_grant_cam_ul40, ran_sens_ul_min20, cam_rate_60_ran_ctrl_grant, ran_ctrl_grant_realloc_s_small, ran_ctrl_grant_headdrop_20, ran_ctrl_grant_realloc_s_small_headdrop_20  
alpha=0.1, epsilon={'control': 0.3, 'camera': 0.3, 'sensors': 0.3}, weights={'control': 10.0, 'camera': 3.0, 'sensors': 1.0}, gamma=0.5  
units: {'train': 300, 'calibration': 150, 'test': 90}; calibration units n=25.0; conformal quantile q=0.160; empirical test coverage P[S<=q]=0.856 (target >= 0.90)  
eta={0: 1.0, 1: 1.0, 3: 1.0}; camera d_v0=0.050 s, scale=0.01 s; scales={'control': 1.0, 'camera': 1.0, 'sensors': 1.0}  
test coverage with 95 % Clopper-Pearson interval (runs as units): 77/90 = 0.856 [0.766, 0.921]  
workloads as units (score = max over repetitions): calibration workloads n=5.0, q=inf, test coverage 18/18 = 1.000 [0.815, 1.000]  
per-method conformal quantile / test coverage: TG-CCS: q=0.160, cov=0.86; TG-CCS (certify top-3): q=0.304, cov=0.88; TG-CCS (certify all): q=0.493, cov=0.86; TG-CCS without gate: q=0.160, cov=0.86; TG-CCS without pruning: q=0.160, cov=0.86; TG-CCS without discard: q=0.159, cov=0.84; TG-CCS without application action: q=0.160, cov=0.86

Workload split: **folds**: test=cam10_s75_p22,cam18_s50_p18,cam18_s75_p26, test=cam10_s50_p18,cam10_s50_p26,cam18_s50_p22, test=cam10_s25_p22,cam18_s25_p18,cam18_s75_p22, test=cam10_s75_p18,cam10_s75_p26,cam18_s25_p26, test=cam10_s25_p18,cam10_s50_p22,cam18_s50_p26, test=cam10_s25_p26,cam18_s25_p22,cam18_s75_p18

| method | mean regret | regret vs best safe action | mean collateral harm | safety-violation rate [95 % CI] | acted | mean J |
|---|---|---|---|---|---|---|
| no action | 5933.589 | 5933.589 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 5935.942 |
| intuitive rule | 5933.589 | 5933.589 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 5935.942 |
| intuitive rule (with RAN grant) | 0.867 | 0.867 | 0.000 | 0.000 [0.000, 0.040] | 1.00 | 3.220 |
| model only (no gate, no conformal, no pruning) | 0.076 | 0.076 | 0.000 | 0.000 [0.000, 0.040] | 1.00 | 2.429 |
| learned policy (k-NN) | 0.086 | 0.086 | 0.000 | 0.000 [0.000, 0.040] | 1.00 | 2.439 |
| per-action conformal gate (OpenTwin-style) | 649.179 | 649.179 | 0.000 | 0.000 [0.000, 0.040] | 1.00 | 651.532 |
| per-action conformal + gate + pruning | 679.260 | 679.260 | 0.000 | 0.000 [0.000, 0.040] | 0.94 | 681.613 |
| TG-CCS | 1337.392 | 1337.392 | 0.000 | 0.000 [0.000, 0.040] | 0.78 | 1339.744 |
| TG-CCS (certify top-3) | 3642.306 | 3642.306 | 0.000 | 0.000 [0.000, 0.040] | 0.39 | 3644.659 |
| TG-CCS (certify all) | 5933.589 | 5933.589 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 5935.942 |
| TG-CCS without gate | 1337.392 | 1337.392 | 0.000 | 0.000 [0.000, 0.040] | 0.78 | 1339.744 |
| TG-CCS without conformal test | 0.076 | 0.076 | 0.000 | 0.000 [0.000, 0.040] | 1.00 | 2.429 |
| TG-CCS without pruning | 1337.392 | 1337.392 | 0.000 | 0.000 [0.000, 0.040] | 0.78 | 1339.744 |
| TG-CCS without discard | 1010.885 | 1010.885 | 0.000 | 0.000 [0.000, 0.040] | 0.83 | 1013.237 |
| TG-CCS without application action | 1337.392 | 1337.392 | 0.000 | 0.000 [0.000, 0.040] | 0.78 | 1339.744 |

## TG-CCS decisions on test units

| workload | rep | threatened | TG-CCS | rule |
|---|---|---|---|---|
| cam10_s75_p22 | 1 | control | none | none |
| cam10_s75_p22 | 2 | control | none | none |
| cam10_s75_p22 | 3 | control | none | none |
| cam10_s75_p22 | 4 | control | none | none |
| cam10_s75_p22 | 5 | control | none | none |
| cam18_s50_p18 | 1 | control | none | none |
| cam18_s50_p18 | 2 | control | none | none |
| cam18_s50_p18 | 3 | control | none | none |
| cam18_s50_p18 | 4 | control | none | none |
| cam18_s50_p18 | 5 | control | none | none |
| cam18_s75_p26 | 1 | control | none | none |
| cam18_s75_p26 | 2 | control | none | none |
| cam18_s75_p26 | 3 | control | none | none |
| cam18_s75_p26 | 4 | control | none | none |
| cam18_s75_p26 | 5 | control | none | none |
| cam10_s50_p18 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p18 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p18 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p18 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p18 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p26 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p26 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p26 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p26 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p26 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s25_p22 | 1 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p22 | 2 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p22 | 3 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p22 | 4 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p22 | 5 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p18 | 1 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p18 | 2 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p18 | 3 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p18 | 4 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p18 | 5 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s75_p22 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p18 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p18 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p18 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p18 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p18 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p26 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p26 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p26 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p26 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p26 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s25_p26 | 1 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p26 | 2 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p26 | 3 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p26 | 4 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p26 | 5 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p18 | 1 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p18 | 2 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p18 | 3 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p18 | 4 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p18 | 5 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s50_p22 | 1 | control | none | none |
| cam10_s50_p22 | 2 | control | none | none |
| cam10_s50_p22 | 3 | control | none | none |
| cam10_s50_p22 | 4 | control | none | none |
| cam10_s50_p22 | 5 | control | none | none |
| cam18_s50_p26 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p26 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p26 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p26 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p26 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s25_p26 | 1 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p26 | 2 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p26 | 3 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p26 | 4 | control | ran_ctrl_grant_realloc_s_small | none |
| cam10_s25_p26 | 5 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 1 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 2 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 3 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 4 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 5 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s75_p18 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p18 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p18 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p18 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p18 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |

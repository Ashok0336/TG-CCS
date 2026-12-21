# TG-CCS offline evaluation

decisions use the observed state of each test run; regret/harm/violation use the mean over repetitions outcome  
control outcome vs N6 action (permutation p-values, all workloads): {'control_miss': 0.6541729135432284, 'breaches': 0.7701149425287356}  
actions (19): none, realloc_s_small, realloc_s_large, headdrop_5, headdrop_20, headdrop_100, realloc_s_small_headdrop_20, tighten_camera, tighten_camera_realloc_s_large, cam_rate_60, cam_rate_60_headdrop_20, ran_ctrl_grant, ran_cam_ul40, ran_ctrl_grant_cam_ul40, ran_sens_ul_min20, cam_rate_60_ran_ctrl_grant, ran_ctrl_grant_realloc_s_small, ran_ctrl_grant_headdrop_20, ran_ctrl_grant_realloc_s_small_headdrop_20  
alpha=0.1, epsilon={'control': 0.3, 'camera': 0.3, 'sensors': 0.3}, weights={'control': 10.0, 'camera': 3.0, 'sensors': 1.0}, gamma=0.5  
units: {'train': 40, 'calibration': 20, 'test': 30}; calibration units n=20; conformal quantile q=0.224; empirical test coverage P[S<=q]=0.833 (target >= 0.90)  
eta={0: 1.0, 1: 1.0, 3: 1.0}; camera d_v0=0.055 s, scale=0.02 s; scales={'control': 1.0, 'camera': 1.0, 'sensors': 1.0}  
test coverage with 95 % Clopper-Pearson interval (runs as units): 25/30 = 0.833 [0.653, 0.944]  
workloads as units (score = max over repetitions): calibration workloads n=4.0, q=inf, test coverage 6/6 = 1.000 [0.541, 1.000]  
per-method conformal quantile / test coverage: TG-CCS: q=0.224, cov=0.83; TG-CCS (certify top-3): q=0.311, cov=0.80; TG-CCS (certify all): q=0.608, cov=0.97; TG-CCS without gate: q=0.224, cov=0.83; TG-CCS without pruning: q=0.224, cov=0.83; TG-CCS without discard: q=0.175, cov=0.87; TG-CCS without application action: q=0.224, cov=0.83

Workload split: **train**: cam10_s25_p18, cam10_s25_p26, cam10_s75_p18, cam10_s75_p26, cam18_s25_p18, cam18_s25_p26, cam18_s75_p18, cam18_s75_p26; **calibration**: cam10_s50_p18, cam10_s50_p26, cam18_s50_p18, cam18_s50_p26; **test**: cam10_s25_p22, cam10_s50_p22, cam10_s75_p22, cam18_s25_p22, cam18_s50_p22, cam18_s75_p22

| method | mean regret | regret vs best safe action | mean collateral harm | safety-violation rate [95 % CI] | acted | mean J |
|---|---|---|---|---|---|---|
| no action | 5964.763 | 5964.763 | 0.000 | 0.000 [0.000, 0.116] | 0.00 | 5967.051 |
| intuitive rule | 5964.763 | 5964.763 | 0.000 | 0.000 [0.000, 0.116] | 0.00 | 5967.051 |
| intuitive rule (with RAN grant) | 0.904 | 0.904 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 3.191 |
| model only (no gate, no conformal, no pruning) | 0.077 | 0.077 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.365 |
| learned policy (k-NN) | 0.086 | 0.086 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.373 |
| per-action conformal gate (OpenTwin-style) | 0.063 | 0.063 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.350 |
| per-action conformal + gate + pruning | 0.063 | 0.063 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.350 |
| TG-CCS | 0.077 | 0.077 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.365 |
| TG-CCS (certify top-3) | 5964.763 | 5964.763 | 0.000 | 0.000 [0.000, 0.116] | 0.00 | 5967.051 |
| TG-CCS (certify all) | 5964.763 | 5964.763 | 0.000 | 0.000 [0.000, 0.116] | 0.00 | 5967.051 |
| TG-CCS without gate | 0.077 | 0.077 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.365 |
| TG-CCS without conformal test | 0.077 | 0.077 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.365 |
| TG-CCS without pruning | 0.077 | 0.077 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.365 |
| TG-CCS without discard | 0.583 | 0.583 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.870 |
| TG-CCS without application action | 0.077 | 0.077 | 0.000 | 0.000 [0.000, 0.116] | 1.00 | 2.365 |

## TG-CCS decisions on test units

| workload | rep | threatened | TG-CCS | rule |
|---|---|---|---|---|
| cam10_s25_p22 | 1 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p22 | 2 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p22 | 3 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p22 | 4 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s25_p22 | 5 | control | ran_ctrl_grant_headdrop_20 | none |
| cam10_s50_p22 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p22 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p22 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p22 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s50_p22 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p22 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p22 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p22 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p22 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam10_s75_p22 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s25_p22 | 1 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 2 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 3 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 4 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s25_p22 | 5 | control | ran_ctrl_grant_realloc_s_small | none |
| cam18_s50_p22 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s50_p22 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 1 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 2 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 3 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 4 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |
| cam18_s75_p22 | 5 | control | ran_ctrl_grant_realloc_s_small_headdrop_20 | none |

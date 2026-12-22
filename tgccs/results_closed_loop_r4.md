# R4 closed loop (live, 60 s scenarios, disturbance at t=20 s, 3 reps)

Frozen models: config/frozen_model_r4.json (eps 0.3, alpha 0.1, q=0.0006; per-action margins q_per_action), config/frozen_model_r4_e04_a02.json (eps 0.4, alpha 0.2, q=0). per_action = per-action conformal policy (R5 pre-registration sec. 5).

| scenario | policy | reps | robot miss | camera late | sensor violation | actions applied |
|---|---|---|---|---|---|---|
| r4_camera_surge_n6 | model | 3 | 0.000 | 0.023 | 0.000 | ['cam_rate_60'] |
| r4_camera_surge_n6 | none | 3 | 0.000 | 0.459 | 0.000 | [] |
| r4_camera_surge_n6 | per_action | 3 | 0.000 | 0.024 | 0.010 | ['cam_rate_60'] |
| r4_camera_surge_n6 | rule | 3 | 0.000 | 0.407 | 0.613 | ['realloc_cam', 'realloc_s_large', 'realloc_cam']; ['realloc_cam'] |
| r4_camera_surge_n6 | tgccs | 3 | 0.000 | 0.023 | 0.000 | ['cam_rate_60'] |
| r4_camera_surge_n6 | tgccs_e04a02 | 3 | 0.000 | 0.022 | 0.000 | ['cam_rate_60'] |
| r4_n6_drop | model | 3 | 0.000 | 0.154 | 0.619 | ['realloc_cam'] |
| r4_n6_drop | none | 3 | 0.000 | 0.653 | 0.000 | [] |
| r4_n6_drop | per_action | 3 | 0.000 | 0.008 | 0.007 | ['cam_rate_60'] |
| r4_n6_drop | rule | 3 | 0.000 | 0.522 | 0.346 | ['realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large']; ['realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam', 'realloc_s_large', 'realloc_cam'] |
| r4_n6_drop | tgccs | 3 | 0.000 | 0.145 | 0.624 | ['realloc_cam'] |
| r4_n6_drop | tgccs_e04a02 | 3 | 0.000 | 0.148 | 0.623 | ['realloc_cam'] |
| r4_radio_surge | model | 3 | 0.000 | 0.031 | 0.000 | ['cam_rate_60'] |
| r4_radio_surge | none | 3 | 0.000 | 0.667 | 0.000 | [] |
| r4_radio_surge | per_action | 3 | 0.000 | 0.025 | 0.015 | ['cam_rate_60'] |
| r4_radio_surge | rule | 3 | 0.000 | 0.668 | 0.631 | ['realloc_cam', 'none', 'realloc_cam'] |
| r4_radio_surge | tgccs | 3 | 0.000 | 0.029 | 0.000 | ['cam_rate_60'] |
| r4_radio_surge | tgccs_e04a02 | 3 | 0.000 | 0.029 | 0.000 | ['cam_rate_60'] |
| r4_sensor_burst | model | 3 | 0.000 | 0.000 | 0.347 | ['headdrop_20', 'ran_mmtc_ul40', 'none'] |
| r4_sensor_burst | none | 3 | 0.000 | 0.000 | 0.878 | [] |
| r4_sensor_burst | per_action | 3 | 0.000 | 0.000 | 0.403 | ['headdrop_20', 'ran_mmtc_ul40', 'none'] |
| r4_sensor_burst | rule | 3 | 0.000 | 0.000 | 0.554 | ['realloc_s_large', 'none', 'realloc_s_large', 'none', 'realloc_s_large', 'none', 'realloc_s_large', 'none', 'realloc_s_large', 'none', 'realloc_s_large', 'none'] |
| r4_sensor_burst | tgccs | 3 | 0.000 | 0.000 | 0.345 | ['headdrop_20', 'ran_mmtc_ul40', 'none'] |
| r4_sensor_burst | tgccs_e04a02 | 3 | 0.000 | 0.000 | 0.346 | ['headdrop_20', 'ran_mmtc_ul40', 'none'] |

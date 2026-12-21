# Closed-loop campaign (R3-RAN testbed, live controller)

75 valid runs. Values: mean [min, max] over repetitions. 'after event' = from 2 s after the load event to the end of the run (per-second KPI series). Actuations = configuration changes applied.


## camera_increase (event: {'t': 20, 'type': 'camera_rate', 'mbps': 18})

| policy | n | robot miss | robot breaches/min | camera late | sensor viol. | robot miss after event | camera late after event | sensor viol. after event | actuations | actions applied |
|---|---|---|---|---|---|---|---|---|---|---|
| no action | 5 | 0.829 [0.791, 0.874] | 512.8 | 0.862 [0.829, 0.929] | 1.000 [1.000, 1.000] | 0.828 [0.792, 0.867] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0 [0, 0] | - |
| intuitive rule | 5 | 0.834 [0.789, 0.881] | 498.9 | 0.870 [0.807, 0.927] | 1.000 [1.000, 1.000] | 0.833 [0.789, 0.882] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0 [0, 0] | - |
| model only | 5 | 0.030 [0.026, 0.034] | 15.6 | 0.878 [0.759, 0.927] | 0.153 [0.149, 0.159] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.152 [0.150, 0.153] | 1.0 [1, 1] | ran_ctrl_grant_realloc_s_small_headdrop_20 x5 |
| TG-CCS (eps 0.3, alpha 0.1) | 5 | 0.298 [0.280, 0.316] | 174.4 | 0.863 [0.818, 0.914] | 0.453 [0.446, 0.457] | 0.021 [0.017, 0.026] | 1.000 [1.000, 1.000] | 0.172 [0.162, 0.178] | 1.0 [1, 1] | ran_ctrl_grant_realloc_s_small_headdrop_20 x5 |
| TG-CCS (eps 0.4, alpha 0.2) | 5 | 0.030 [0.025, 0.036] | 17.1 | 0.876 [0.784, 0.961] | 0.151 [0.145, 0.155] | 0.000 [0.000, 0.001] | 1.000 [1.000, 1.000] | 0.148 [0.143, 0.158] | 1.0 [1, 1] | ran_ctrl_grant_realloc_s_small_headdrop_20 x5 |

## ran_contention (event: {'t': 20, 'type': 'camera_rate', 'mbps': 35})

| policy | n | robot miss | robot breaches/min | camera late | sensor viol. | robot miss after event | camera late after event | sensor viol. after event | actuations | actions applied |
|---|---|---|---|---|---|---|---|---|---|---|
| no action | 5 | 0.835 [0.799, 0.884] | 494.4 | 0.726 [0.607, 0.855] | 0.990 [0.974, 1.000] | 0.838 [0.802, 0.886] | 0.902 [0.862, 0.973] | 1.000 [1.000, 1.000] | 0.0 [0, 0] | - |
| intuitive rule | 5 | 0.821 [0.797, 0.873] | 537.6 | 0.679 [0.589, 0.854] | 0.988 [0.980, 1.000] | 0.829 [0.808, 0.868] | 0.923 [0.870, 0.973] | 1.000 [1.000, 1.000] | 0.0 [0, 0] | - |
| model only | 5 | 0.020 [0.018, 0.024] | 14.6 | 0.730 [0.614, 0.848] | 0.017 [0.008, 0.029] | 0.000 [0.000, 0.000] | 0.921 [0.873, 0.986] | 0.000 [0.000, 0.000] | 1.0 [1, 1] | ran_ctrl_grant_realloc_s_small x5 |
| TG-CCS (eps 0.3, alpha 0.1) | 5 | 0.021 [0.018, 0.024] | 12.4 | 0.743 [0.571, 0.853] | 0.018 [0.010, 0.028] | 0.000 [0.000, 0.001] | 0.926 [0.827, 0.997] | 0.000 [0.000, 0.000] | 1.0 [1, 1] | ran_ctrl_grant_realloc_s_small x5 |
| TG-CCS (eps 0.4, alpha 0.2) | 5 | 0.020 [0.018, 0.023] | 14.1 | 0.753 [0.646, 0.855] | 0.018 [0.009, 0.029] | 0.000 [0.000, 0.001] | 0.934 [0.865, 1.000] | 0.000 [0.000, 0.000] | 1.0 [1, 1] | ran_ctrl_grant_realloc_s_small x5 |

## sensor_burst (event: {'t': 20, 'type': 'sensors', 'n': 50, 'duration': 35})

| policy | n | robot miss | robot breaches/min | camera late | sensor viol. | robot miss after event | camera late after event | sensor viol. after event | actuations | actions applied |
|---|---|---|---|---|---|---|---|---|---|---|
| no action | 5 | 0.831 [0.799, 0.885] | 507.2 | 1.000 [1.000, 1.000] | 0.999 [0.999, 1.000] | 0.837 [0.806, 0.882] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0 [0, 0] | - |
| intuitive rule | 5 | 0.835 [0.792, 0.873] | 494.1 | 1.000 [1.000, 1.000] | 0.999 [0.998, 1.000] | 0.834 [0.789, 0.871] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0 [0, 0] | - |
| model only | 5 | 0.021 [0.019, 0.025] | 10.7 | 1.000 [1.000, 1.000] | 0.490 [0.483, 0.496] | 0.000 [0.000, 0.001] | 1.000 [1.000, 1.000] | 0.347 [0.338, 0.359] | 3.0 [3, 3] | ran_ctrl_grant_realloc_s_small x10, ran_ctrl_grant_realloc_s_small_headdrop_20 x5 |
| TG-CCS (eps 0.3, alpha 0.1) | 5 | 0.021 [0.018, 0.024] | 13.3 | 1.000 [1.000, 1.000] | 0.492 [0.486, 0.499] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.350 [0.343, 0.361] | 3.0 [3, 3] | ran_ctrl_grant_realloc_s_small x10, ran_ctrl_grant_realloc_s_small_headdrop_20 x5 |
| TG-CCS (eps 0.4, alpha 0.2) | 5 | 0.021 [0.018, 0.025] | 11.1 | 1.000 [1.000, 1.000] | 0.492 [0.483, 0.505] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.349 [0.339, 0.368] | 3.0 [3, 3] | ran_ctrl_grant_realloc_s_small x10, ran_ctrl_grant_realloc_s_small_headdrop_20 x5 |

## Actuation latency per domain (all runs, ms)

| domain | n | median | p95 | max |
|---|---|---|---|---|
| app | 75 | 58 | 92 | 96 |
| n6 | 75 | 375 | 938 | 952 |
| ran | 75 | 51 | 52 | 52 |

# TG-CCS sensitivity to the production-cost weights, 6-fold workload CV, alpha=0.1

| weights (control, camera, sensors) | method | regret | regret vs best safe action | collateral harm | violation rate [95 % CI] | decisions changed vs reference | acted |
|---|---|---|---|---|---|---|---|
| reference (10, 3, 1) | TG-CCS | 0.222 | 0.222 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 0.81 |
| reference (10, 3, 1) | intuitive rule | 0.551 | 0.551 | 0.011 | 0.033 [0.007, 0.094] | 0.00 | 0.49 |
| reference (10, 3, 1) | model only (no gate, no conformal, no pruning) | 0.101 | 0.101 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 1.00 |
| reference (10, 3, 1) | learned policy (k-NN) | 0.410 | 0.410 | 0.074 | 0.111 [0.055, 0.195] | 0.00 | 0.91 |
| equal (1, 1, 1) | TG-CCS | 0.558 | 0.558 | 0.000 | 0.000 [0.000, 0.040] | 0.39 | 0.44 |
| equal (1, 1, 1) | intuitive rule | 0.357 | 0.357 | 0.006 | 0.056 [0.018, 0.125] | 0.20 | 0.69 |
| equal (1, 1, 1) | model only (no gate, no conformal, no pruning) | 0.096 | 0.096 | 0.000 | 0.000 [0.000, 0.040] | 0.06 | 1.00 |
| equal (1, 1, 1) | learned policy (k-NN) | 0.187 | 0.187 | 0.028 | 0.111 [0.055, 0.195] | 0.43 | 1.00 |
| control-dominant (30, 3, 1) | TG-CCS | 0.222 | 0.222 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 0.81 |
| control-dominant (30, 3, 1) | intuitive rule | 0.551 | 0.551 | 0.011 | 0.033 [0.007, 0.094] | 0.00 | 0.49 |
| control-dominant (30, 3, 1) | model only (no gate, no conformal, no pruning) | 0.101 | 0.101 | 0.000 | 0.000 [0.000, 0.040] | 0.00 | 1.00 |
| control-dominant (30, 3, 1) | learned policy (k-NN) | 0.411 | 0.411 | 0.067 | 0.089 [0.039, 0.168] | 0.13 | 0.87 |
| camera-heavy (10, 10, 1) | TG-CCS | 0.068 | 0.068 | 0.000 | 0.000 [0.000, 0.040] | 0.22 | 0.98 |
| camera-heavy (10, 10, 1) | intuitive rule | 0.655 | 0.655 | 0.038 | 0.033 [0.007, 0.094] | 0.00 | 0.49 |
| camera-heavy (10, 10, 1) | model only (no gate, no conformal, no pruning) | 0.079 | 0.079 | 0.000 | 0.000 [0.000, 0.040] | 0.06 | 1.00 |
| camera-heavy (10, 10, 1) | learned policy (k-NN) | 0.847 | 0.847 | 0.248 | 0.111 [0.055, 0.195] | 0.10 | 0.91 |
| sensor-heavy (10, 3, 5) | TG-CCS | 2.822 | 2.822 | 0.000 | 0.000 [0.000, 0.040] | 0.39 | 0.44 |
| sensor-heavy (10, 3, 5) | intuitive rule | 0.769 | 0.769 | 0.019 | 0.056 [0.018, 0.125] | 0.51 | 1.00 |
| sensor-heavy (10, 3, 5) | model only (no gate, no conformal, no pruning) | 0.515 | 0.515 | 0.000 | 0.000 [0.000, 0.040] | 0.06 | 1.00 |
| sensor-heavy (10, 3, 5) | learned policy (k-NN) | 0.822 | 0.822 | 0.105 | 0.111 [0.055, 0.195] | 0.44 | 1.00 |
| reversed (1, 3, 10) | TG-CCS | 6.030 | 5.993 | 0.000 | 0.000 [0.000, 0.040] | 0.44 | 0.39 |
| reversed (1, 3, 10) | intuitive rule | 1.552 | 1.515 | 0.019 | 0.056 [0.018, 0.125] | 0.51 | 1.00 |
| reversed (1, 3, 10) | model only (no gate, no conformal, no pruning) | 1.121 | 1.085 | 0.000 | 0.000 [0.000, 0.040] | 0.06 | 1.00 |
| reversed (1, 3, 10) | learned policy (k-NN) | 0.463 | 0.426 | 0.174 | 0.144 [0.079, 0.234] | 0.50 | 1.00 |

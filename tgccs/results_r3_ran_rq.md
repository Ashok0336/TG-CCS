# R3-RAN results: RQ1-RQ4 and plain units

1710 rows, 18 workloads x 19 actions x reps; outcomes are means over repetitions; 'noticeable' = change > 0.05; tolerance epsilon = 0.3; breaches per minute = breaches x 6.67.

## RQ1: does fixing the robot harm other services?

| action | domain | robot helped (miss down > 0.05) | camera harmed > 0.05 | sensors harmed > 0.05 | any other harmed > epsilon | mean robot miss | mean camera late | mean sensor viol |
|---|---|---|---|---|---|---|---|---|
| none | none | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.790 | 0.708 | 1.000 |
| realloc_s_small | N6 only | 0/18 [0.00, 0.19] | 6/18 [0.13, 0.59] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.796 | 0.749 | 0.667 |
| realloc_s_large | N6 only | 0/18 [0.00, 0.19] | 5/18 [0.10, 0.53] | 0/18 [0.00, 0.19] | 1/18 [0.00, 0.27] | 0.807 | 0.781 | 0.240 |
| headdrop_5 | N6 only | 0/18 [0.00, 0.19] | 4/18 [0.06, 0.48] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.800 | 0.705 | 0.433 |
| headdrop_20 | N6 only | 0/18 [0.00, 0.19] | 5/18 [0.10, 0.53] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.802 | 0.721 | 0.501 |
| headdrop_100 | N6 only | 0/18 [0.00, 0.19] | 4/18 [0.06, 0.48] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.791 | 0.722 | 0.955 |
| realloc_s_small_headdrop_20 | N6 only | 0/18 [0.00, 0.19] | 4/18 [0.06, 0.48] | 0/18 [0.00, 0.19] | 1/18 [0.00, 0.27] | 0.795 | 0.761 | 0.131 |
| tighten_camera | N6 only | 0/18 [0.00, 0.19] | 8/18 [0.22, 0.69] | 0/18 [0.00, 0.19] | 2/18 [0.01, 0.35] | 0.796 | 0.810 | 0.998 |
| tighten_camera_realloc_s_large | N6 only | 0/18 [0.00, 0.19] | 9/18 [0.26, 0.74] | 0/18 [0.00, 0.19] | 2/18 [0.01, 0.35] | 0.790 | 0.824 | 0.033 |
| cam_rate_60 | application (+N6) | 1/18 [0.00, 0.27] | 3/18 [0.04, 0.41] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.794 | 0.419 | 1.000 |
| cam_rate_60_headdrop_20 | application (+N6) | 0/18 [0.00, 0.19] | 1/18 [0.00, 0.27] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.802 | 0.419 | 0.395 |
| ran_ctrl_grant | RAN only | 18/18 [0.81, 1.00] | 6/18 [0.13, 0.59] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.000 | 0.740 | 1.000 |
| ran_cam_ul40 | RAN only | 0/18 [0.00, 0.19] | 5/18 [0.10, 0.53] | 0/18 [0.00, 0.19] | 2/18 [0.01, 0.35] | 0.798 | 0.787 | 0.995 |
| ran_ctrl_grant_cam_ul40 | RAN only | 18/18 [0.81, 1.00] | 7/18 [0.17, 0.64] | 0/18 [0.00, 0.19] | 2/18 [0.01, 0.35] | 0.000 | 0.788 | 0.998 |
| ran_sens_ul_min20 | RAN only | 0/18 [0.00, 0.19] | 4/18 [0.06, 0.48] | 0/18 [0.00, 0.19] | 1/18 [0.00, 0.27] | 0.796 | 0.722 | 1.000 |
| cam_rate_60_ran_ctrl_grant | cross-domain (RAN + N6/app) | 18/18 [0.81, 1.00] | 1/18 [0.00, 0.27] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.000 | 0.385 | 1.000 |
| ran_ctrl_grant_realloc_s_small | cross-domain (RAN + N6/app) | 18/18 [0.81, 1.00] | 4/18 [0.06, 0.48] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.000 | 0.745 | 0.667 |
| ran_ctrl_grant_headdrop_20 | cross-domain (RAN + N6/app) | 18/18 [0.81, 1.00] | 3/18 [0.04, 0.41] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.000 | 0.715 | 0.502 |
| ran_ctrl_grant_realloc_s_small_headdrop_20 | cross-domain (RAN + N6/app) | 18/18 [0.81, 1.00] | 7/18 [0.17, 0.64] | 0/18 [0.00, 0.19] | 0/18 [0.00, 0.19] | 0.000 | 0.758 | 0.131 |

## RQ2: does the domain of the action matter?

Per workload, the best robot outcome reachable in each domain (mean over repetitions), summarised over workloads.

| domain | actions | robot miss: mean of per-workload best [min, max] | breaches/min: mean [min, max] | workloads where robot miss < 0.05 |
|---|---|---|---|---|
| N6 only | 8 | 0.769 [0.748, 0.783] | 505.2 [362.7, 572.0] | 0/18 [0.00, 0.19] |
| RAN only | 4 | 0.000 [0.000, 0.000] | 0.0 [0.0, 0.0] | 18/18 [0.81, 1.00] |
| application (+N6) | 2 | 0.785 [0.746, 0.805] | 556.0 [418.7, 636.0] | 0/18 [0.00, 0.19] |
| cross-domain (RAN + N6/app) | 4 | 0.000 [0.000, 0.000] | 0.0 [0.0, 0.0] | 18/18 [0.81, 1.00] |
| none | 1 | 0.790 [0.746, 0.812] | 596.7 [464.0, 677.3] | 0/18 [0.00, 0.19] |

Delay share per path segment without action (telemetry, mean over workloads [min, max]):

| service | RAN | UPF | N6 | workloads where RAN dominates (share >= 0.5) |
|---|---|---|---|---|
| control | 1.00 [1.00, 1.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 18/18 [0.81, 1.00] |
| camera | 0.70 [0.23, 0.91] | 0.00 [0.00, 0.00] | 0.30 [0.09, 0.77] | 15/18 [0.59, 0.96] |
| sensors | 0.01 [0.00, 0.04] | 0.00 [0.00, 0.00] | 0.99 [0.96, 1.00] | 0/18 [0.00, 0.19] |

## RQ3: regimes of Proposition 1 vs the measured best sensor action (N6/application actions)

Best = lowest mean sensor violation among N6/application actions whose camera change stays within epsilon (ties within 0.02 resolved towards the regime's family; 'none' if no action improves the sensors by > 0.05).

| workload | regime (Prop. 1) | S [Mbit/s] | lambda_s | rho_HD | best measured action | sensor viol (none -> best) | in regime family? |
|---|---|---|---|---|---|---|---|
| cam10_s25_p18 | infeasible | -2.1 | 2.0 | 1.84 | realloc_s_small | 1.00 -> 0.00 | no |
| cam10_s25_p22 | contested | 1.9 | 2.0 | 1.84 | realloc_s_small | 1.00 -> 0.00 | no |
| cam10_s25_p26 | plenty | 5.9 | 2.0 | 1.84 | realloc_s_small | 1.00 -> 0.00 | yes |
| cam10_s50_p18 | infeasible | -2.1 | 4.0 | 2.84 | realloc_s_large | 1.00 -> 0.00 | no |
| cam10_s50_p22 | infeasible | 1.9 | 4.0 | 2.84 | realloc_s_large | 1.00 -> 0.00 | no |
| cam10_s50_p26 | plenty | 5.9 | 4.0 | 2.84 | realloc_s_large | 1.00 -> 0.00 | yes |
| cam10_s75_p18 | infeasible | -2.1 | 6.0 | 3.84 | tighten_camera_realloc_s_large | 1.00 -> 0.16 | no |
| cam10_s75_p22 | infeasible | 1.9 | 6.0 | 3.84 | tighten_camera_realloc_s_large | 1.00 -> 0.09 | no |
| cam10_s75_p26 | contested | 5.9 | 6.0 | 3.84 | tighten_camera_realloc_s_large | 1.00 -> 0.15 | no |
| cam18_s25_p18 | infeasible | -18.1 | 2.0 | 1.84 | realloc_s_small | 1.00 -> 0.00 | no |
| cam18_s25_p22 | infeasible | -14.1 | 2.0 | 1.84 | realloc_s_small | 1.00 -> 0.00 | no |
| cam18_s25_p26 | infeasible | -10.1 | 2.0 | 1.84 | realloc_s_small | 1.00 -> 0.00 | no |
| cam18_s50_p18 | infeasible | -18.1 | 4.0 | 2.84 | realloc_s_large | 1.00 -> 0.00 | no |
| cam18_s50_p22 | infeasible | -14.1 | 4.0 | 2.84 | realloc_s_large | 1.00 -> 0.00 | no |
| cam18_s50_p26 | infeasible | -10.1 | 4.0 | 2.84 | realloc_s_large | 1.00 -> 0.00 | no |
| cam18_s75_p18 | infeasible | -18.1 | 6.0 | 3.84 | tighten_camera_realloc_s_large | 1.00 -> 0.18 | no |
| cam18_s75_p22 | infeasible | -14.1 | 6.0 | 3.84 | tighten_camera_realloc_s_large | 1.00 -> 0.02 | no |
| cam18_s75_p26 | infeasible | -10.1 | 6.0 | 3.84 | tighten_camera_realloc_s_large | 1.00 -> 0.00 | no |

Agreement: 2/18 [0.01, 0.35] workloads.

## RQ4: accuracy of the predicted collateral change on held-out workloads (6-fold CV, per run)

error = predicted change - measured change (negative = harm under-predicted).

| domain | service | n | mean abs. error | bias | |error| <= 0.1 | under-predicted by > 0.1 |
|---|---|---|---|---|---|---|
| N6 only | camera | 720 | 0.125 | -0.001 | 0.60 | 0.20 |
| N6 only | control | 720 | 0.041 | -0.007 | 0.85 | 0.10 |
| N6 only | sensors | 720 | 0.084 | -0.064 | 0.71 | 0.23 |
| RAN only | camera | 360 | 0.128 | -0.000 | 0.68 | 0.16 |
| RAN only | control | 360 | 0.027 | +0.006 | 0.91 | 0.04 |
| RAN only | sensors | 360 | 0.003 | -0.000 | 1.00 | 0.00 |
| application (+N6) | camera | 180 | 0.223 | -0.035 | 0.29 | 0.37 |
| application (+N6) | control | 180 | 0.044 | -0.008 | 0.84 | 0.11 |
| application (+N6) | sensors | 180 | 0.037 | -0.021 | 0.88 | 0.12 |
| cross-domain (RAN + N6/app) | camera | 360 | 0.121 | +0.001 | 0.64 | 0.18 |
| cross-domain (RAN + N6/app) | control | 360 | 0.012 | +0.012 | 0.98 | 0.00 |
| cross-domain (RAN + N6/app) | sensors | 360 | 0.057 | +0.001 | 0.77 | 0.12 |

## Outcomes of each method's choices in plain units (6-fold CV test runs, mean outcome of the chosen action)

| method | acted | robot miss | robot breaches / min | camera late | sensor violation |
|---|---|---|---|---|---|
| no action | 0.00 | 0.790 | 596.7 | 0.708 | 1.000 |
| intuitive rule | 0.00 | 0.790 | 596.7 | 0.708 | 1.000 |
| intuitive rule (with RAN grant) | 1.00 | 0.000 | 0.0 | 0.740 | 1.000 |
| model only (no gate, no conformal, no pruning) | 1.00 | 0.000 | 0.0 | 0.762 | 0.143 |
| learned policy (k-NN) | 1.00 | 0.000 | 0.0 | 0.744 | 0.194 |
| per-action conformal gate (OpenTwin-style) | 1.00 | 0.090 | 64.8 | 0.697 | 0.265 |
| per-action conformal + gate + pruning | 0.94 | 0.089 | 66.0 | 0.720 | 0.313 |
| TG-CCS | 0.78 | 0.176 | 137.1 | 0.754 | 0.323 |
| TG-CCS (certify top-3) | 0.39 | 0.486 | 370.0 | 0.692 | 0.774 |
| TG-CCS (certify all) | 0.00 | 0.790 | 596.7 | 0.708 | 1.000 |
| TG-CCS without gate | 0.78 | 0.176 | 137.1 | 0.754 | 0.323 |
| TG-CCS without conformal test | 1.00 | 0.000 | 0.0 | 0.762 | 0.143 |
| TG-CCS without pruning | 0.78 | 0.176 | 137.1 | 0.754 | 0.323 |
| TG-CCS without discard | 0.83 | 0.133 | 102.7 | 0.685 | 0.667 |
| TG-CCS without application action | 0.78 | 0.176 | 137.1 | 0.754 | 0.323 |

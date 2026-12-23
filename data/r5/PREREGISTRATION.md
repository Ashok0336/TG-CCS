# R5 confirmatory test: pre-registration (written 2026-12-22, before any R5 data)

Purpose: test the guarantee over workloads, not only over runs, and test whether TG-CCS is significantly better
with data that played no part in designing, fitting or calibrating any method. Everything below is fixed now;
the R5 report states any deviation.

## 1. Why a new test

R4 (1440 runs, 24 workloads) showed: TG-CCS same-run safety violation 5/120 (one workload), within alpha = 0.1;
the per-action conformal check (OpenTwin-style) and the k-NN policy had lower regret; TG-CCS was not
significantly better than the intuitive rule or model-only over workloads. The pre-specified 6-fold split left 7
calibration workloads per fold, fewer than the 9 a workload-level guarantee needs at alpha = 0.1, so the workload-level guarantee was
only answered with a post-hoc split. No method is changed after R4: R5 tests the R4 methods as they are.

## 2. Workloads (12, none in R4)

Same base configuration as R4 (robot Configured-Grant-style grant in every cell; N6 queues camera [P-4, P-1],
robot [1, 2], sensors [3, 6] Mbit/s), same 12 actions, 15 s runs, window 4-13 s, telemetry on repetitions 1-2 of
`none`, **3 repetitions** -> 432 runs. Intensities chosen from the R4 onset curves, not from any R5 run; no smoke
tuning.

| Disturbance | Workloads |
|---|---|
| D1 N6 capacity drop | camera 8 / N6 13; camera 11 / N6 15; camera 14 / N6 18 Mbit/s (25 sensors) |
| D2 sensor burst (N6 24) | camera 8 / 60 sensors; camera 11 / 65; camera 14 / 70 |
| D3 camera surge at N6 22 | camera 15 / 17 / 19 Mbit/s |
| D4 camera surge, radio-limited (N6 40) | camera 29; camera 31; camera 29 + 4 Mbit/s background uplink |

Config: `industrial_traffic/campaign_r5.json`.

## 3. Models (fitted on R4 only)

* Training / calibration: the 24 R4 workloads split at random (seed 20261204) into **12 training and 12
  calibration workloads** (calibration share 0.5). 12 >= 9, so the workload-level quantile is finite.
* Predictor, score scales and k-NN on the training workloads; conformal quantiles on the calibration workloads.
* Parameters unchanged: epsilon = 0.3, alpha = 0.1, cost weights 10 / 3 / 1, breach term as a ratio of control
  cycles, gate share gamma = 0.5, TG-CCS top-1 certification, no pruning.
* Methods: no action, intuitive rule, model only, k-NN, per-action conformal (OpenTwin-style), per-action
  conformal + gate, TG-CCS (run-level quantile, as in R4), **TG-CCS (workload-level quantile)** = the same
  method with the quantile of the per-workload maximum score (the version that carries the workload-level
  guarantee), and the R4 ablations.

## 4. Endpoints (all on the 12 R5 test workloads)

* **E1 (workload-level guarantee) coverage:** share of test workloads whose score (max over repetitions) is at
  or below the workload-level quantile; target >= 0.90. With 12 workloads the 95 % Clopper-Pearson interval is
  reported; the test is descriptive (12 workloads cannot confirm 0.90 tightly) and this is stated.
* **E2 (workload-level guarantee) safety:** same-run safety violations of both TG-CCS versions, per run (36) and per workload
  (a workload counts as violated if any repetition is), with 95 % intervals; bound alpha = 0.1.
* **E3 (significance of the comparison) regret:** per-workload mean regret; two-sided Wilcoxon signed-rank test (zero differences
  split) of TG-CCS (run-level) against the four primary baselines intuitive rule, model only, k-NN and
  per-action conformal; **Holm correction over these four**, family-wise 0.05. "Better" is claimed only for a
  comparison significant after Holm. The same four tests for TG-CCS (workload-level) are reported as secondary.
* **E4 collateral harm:** per method, share of decisions that degrade a healthy service by more than epsilon.
* Also reported: acted share, futile actions, per-service violations, gate decision changes, and the R4 + R5
  pooled numbers (labelled as pooled).

Truth for regret and harm: mean outcome over the 3 repetitions (as in R4); safety violations: same run.

## 5. Live check of the per-action baseline

After R5: the per-action conformal policy added to the closed-loop controller and run live in the
`r4_n6_drop` scenario (3 repetitions), next to the existing TG-CCS / model-only / rule runs. Its frozen margins
come from the R4 freeze calibration (unchanged split).

## 6. What will be reported whatever the outcome

All endpoints above, including those unfavourable to TG-CCS. The paper's claims are written from E1-E4.

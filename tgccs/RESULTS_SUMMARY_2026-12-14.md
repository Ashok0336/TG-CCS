# TG-CCS results summary (all measured; R3-RAN campaign + closed loop), 2026-12-14

Sources: R3-RAN counterfactual campaign `industrial_traffic/results_r3_ran_2026-12-13/` (1710/1710 cells: 18 workloads x 19 actions x 5 reps),
closed-loop campaign `tgccs/results_closed_loop_r3/` (75/75 runs: 3 scenarios x 5 policies x 5 reps).

## Files
| result | file | figure |
|---|---|---|
| decision quality, 6-fold CV, all baselines | results_r3_ran_cv6.md | - |
| RQ1-RQ4 + plain units | results_r3_ran_rq.md | fig_domain (RQ2), fig_method (b: RQ3) |
| stress test, 7 predictor errors | results_stress_r3_ran_cv6.md | - |
| epsilon/alpha sweep with baselines | results_sweep_r3_ran_cv6.md | fig_tradeoff |
| closed loop | results_closed_loop_r3.md | fig_closed_loop, fig_teaser (b) |
| decision time | results_decision_time_r3_ran.md | - |
| telemetry overhead | results_telemetry_overhead_r3_ran.md | - |

## Key numbers
- RQ2 domain: robot delay share RAN 1.00 (18/18 workloads), sensors N6 0.99, camera RAN 0.70 [0.23, 0.91]. N6/application actions leave robot misses at 0.77-0.80 (0/18 workloads fixed); every action with the RAN robot grant gives 0.00 (18/18).
- RQ1 harm of the obvious N6 fix: large sensor reallocation never helps the robot (0/18) and worsens the camera by > 0.05 in 5/18 workloads (small: 6/18).
- RQ3: Proposition 1 regime matches the measured best sensor action in 2/18 workloads (camera requirement overestimated; camera is RAN-limited). NEGATIVE - report.
- RQ4: predicted collateral change, mean abs. error: robot 0.01-0.04, sensors 0.003-0.08, camera 0.12-0.22.
- Decision quality (eps 0.3, alpha 0.1, CV): regret TG-CCS 1337 (acts 78 %), per-action conformal 649, RAN rule 0.87, model-only 0.076, k-NN 0.086, no action 5934; robot miss of chosen action: TG-CCS 0.18, per-action 0.09, others 0.00. TG-CCS does NOT have the best regret.
- Safety (sweep, same-run violations vs promised alpha, 18 settings): TG-CCS within alpha in 18/18; per-action conformal gate exceeds alpha in 4/18 (all alpha 0.05, by <= 2.8 points, not statistically significant with 90 test runs); model-only and RAN rule up to 0.289 at eps 0.05.
- Conformal coverage 5-7 points below nominal at every alpha (0.93/0.86/0.73); workload-level coverage 18/18. Disclose.
- Closed loop (5 runs each): no action robot miss 0.83-0.84; intuitive N6 rule same (never acts on robot threats); model-only, TG-CCS (both operating points) robot miss 0.02-0.03 overall, 0.00 after acting, 1-3 actuations per run (no oscillation after the fix). Default TG-CCS waits in camera_increase (acts only after the load event: 0.30 overall vs 0.03). Camera stays RAN-limited (late 0.73-1.00) for all policies.
- Actuation latency (closed loop): RAN 51 ms median (p95 52), application 58 ms (p95 92), N6 375 ms (p95 938).
- Decision time (19 actions): median 0.23 ms, p95 0.39 ms.
- Telemetry capture: no measurable KPI effect (median paired differences ~0, far below repetition noise); CPU not measured.

## Method changes after seeing data (disclose)
1. Harm-only conformal score (only harm counts; validity proof unchanged) - adopted after first R3-RAN evaluation.
2. Bug fixes: RAN effects were not fitted in the CV evaluation; predicted breaches now scale with predicted robot miss.
3. Closed loop: predictor started from the observed state with an active RAN policy (dropping the robot grant looked harmless; caused oscillation, up to 20 actuations/run). Fixed (selector.base_state); runs before the fix kept in results_closed_loop_r3/superseded_predictor_bug/.
4. Looser operating point (eps 0.4, alpha 0.2) chosen from the sweep before the closed-loop runs.

## Operational notes
- slice-ctrl xApp segfaulted twice during R3-RAN; health checks stopped the campaign; affected cells discarded and re-run; watchdog with full RAN-control restart.

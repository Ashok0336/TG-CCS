# Earlier campaigns (first version of the study)

These campaigns were run for the first version of the article. They are kept for transparency and are
**not** used for the results of the current version, except where listed below. The article explains the
change in its Discussion ("Changes made after the first evaluation").

| Folder | Campaign | Runs |
|---|---|---|
| `r2_n6/` | R2: N6 and application actions on the stock radio stack | 990 |
| `r3_ran/` | R3-RAN: all 19 actions on the RAN-controlled prototype | 1710 |
| `r3_ran_grid/` | R3-RAN grid: finer RAN quota and grant levels | 300 |
| `closed_loop_r3.tar.xz` | R3 closed-loop scenarios | 75 |

## Why they were superseded

* **Robot deadline misses.** In R3 the robot missed 75–81 % of its deadlines in every workload. The cause is the
  scheduling-request-based uplink access delay of the emulated radio (5 ms TDD period, two uplink slots), not
  congestion: the robot alone on an idle network already missed 35–39 % (stock images) to 52 % (prototype) of
  its 20 ms deadlines. In the current version the per-slice proactive uplink grant is part of the base
  configuration (configured-grant-style provisioning) and not a corrective action.
* **Sensors failing by construction.** 25–75 sensors at 10 Hz and 1000 B offer 2–6 Mbit/s, but the sensor N6
  queue was capped at 2 Mbit/s, so the sensors violated their freshness target in every no-action run.
* **Camera already failing.** In about half of the workloads the camera was late before any action.
* As a result, collateral harm to a healthy service was possible in only about half of the decisions, and the
  production cost was dominated by the robot term.

The current campaigns (`../r4`, `../r5`, `../closed_loop_r4`) start from a healthy network, so that collateral
harm is observable in every decision.

## What is still used from these campaigns

* `r2_n6/`: test of Proposition 1 (action regimes) on the campaign whose assumptions it needs; it matched the
  measured best action class in 9 of 18 workloads (Appendix B of the article).
* `r3_ran_grid/`: characterization of the robot's uplink grant across loads (Section "Characterization of the
  Simulated Radio"): without a RAN policy the robot missed 66–89 % of its deadlines in all 30 runs; with a grant
  for its slice (three grant sizes) it had no survival breach and at most 0.7 % misses in any of the 90 runs.
* The N6 and RAN enforcement validation (`../qos_validation`) was run on the same prototype and remains valid.

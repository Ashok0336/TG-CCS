# R4 campaign design: healthy start, controlled congestion in either domain

Redesign after the first evaluation (2026-12-21): healthy start, an observable telemetry gate, observable collateral harm and a common cost scale. Everything below is fixed **before**
any R4 data is seen.

## 1. What was wrong with R2 / R3-RAN (measured 2026-12-21)

| Finding | Evidence |
|---|---|
| Robot fails without any congestion | Robot alone on an idle network: prototype p50 23.4 ms, 52 % misses; stock OAI p50 19.0 ms, 35–39 % misses (deadline 20 ms). xApp off: no change. Each extra UE adds delay (4 UEs: 30 ms). Cause: SR-based uplink access delay of the RF-simulated radio (5 ms TDD, 2 UL slots, k2 = 6). |
| Robot grant = Configured-Grant-style fix of the access delay | With the per-slice proactive grant: p50 7.7 ms, 0 % misses, at every load. |
| Sensors fail by construction | 25–75 sensors x 10 Hz x 1000 B = 2–6 Mbit/s, sensor N6 queue capped at 2 Mbit/s → AoI violation 1.00 in every R2 and R3 'none' cell. |
| Camera already failing in half the workloads | camera 18 Mbit/s above the N6 queue in most R2/R3 workloads → late 0.96–1.00 before any action. |
| Proposition 1 on R2 (where its assumption holds) | 9/18 workloads [0.26, 0.74]: right in all 9 'plenty' workloads, wrong in all 9 'contested/infeasible' ones (exactly those where the camera was already failing). |

## 2. Healthy-start operating point (pilots 1–2, 2026-12-21, RAN prototype, 2 reps x 15 s)

Robot grant on as part of the **provisioning** (the CG-style configuration an operator sets for periodic URLLC),
sensor N6 queue sized to the sensor load:

| Load | Robot miss | Camera late | Sensor AoI violation |
|---|---|---|---|
| camera 4–14 Mbit/s, 10–25 sensors, N6 not limiting | 0.000 (p50 7.7 ms) | 0.00 (p95 36–66 ms) | 0.00 |
| camera 18 / 22 / 26 Mbit/s, N6 not limiting | 0.000 | 0.00 / 0.03 / 0.15 | 0.00 |
| camera 10, N6 parent 20 / 16 / 14 / 12 Mbit/s | 0.000 | 0.00 / 0.39 / 1.00 / 1.00 | 0.00 |
| same without the grant | 0.39–0.52 | 0.00 | 0.00 |

→ the camera becomes **radio-limited** above ~22 Mbit/s and **N6-limited** below ~16 Mbit/s of N6 capacity.

## 3. R4 design

**Baseline (every cell):** robot grant on (not an action any more); N6 parent 24 Mbit/s; queues camera
[14, 20], robot [1, 2], sensors [3, 6] Mbit/s; camera 10 or 12 Mbit/s; 25 sensors (2 Mbit/s). All services
healthy → collateral harm is observable.

**Disturbance = the workload** (one per workload, 3 intensities each, 2 base camera rates → 24 workloads):

| Disturbance | Intensities | Where the delay arises | Right domain |
|---|---|---|---|
| D1 N6 capacity drop | parent 18 / 16 / 14 Mbit/s | N6 (camera queue) | N6 reallocation, camera rate |
| D2 sensor burst | 50 / 75 / 100 sensors (4 / 6 / 8 Mbit/s) | N6 (sensor queue) | N6 reallocation, head-drop |
| D3 camera surge | camera x1.8 / x2.2 / x2.6 | N6 and radio uplink | camera rate, N6 |
| D4 radio contention | background uplink 8 / 12 / 16 Mbit/s from the sensor UE (mMTC slice) | radio uplink (camera) | RAN slice quota, camera rate |

The same symptom (camera late) arises in N6 (D1) or in the radio (D4), so the telemetry gate has a real
decision to make.

**Actions (12):** none; N6: realloc to camera, realloc to sensors (small/large), head-drop 20,
realloc+head-drop; application: camera rate 60 %; RAN: cap mMTC uplink 40 %, eMBB uplink minimum 60 %;
cross-domain: cap mMTC UL + camera rate 60 %, realloc-to-camera + camera rate 60 %, cap mMTC UL + head-drop.
Several actions help one service by taking from another (e.g. capping the mMTC uplink helps the camera
but can harm the sensors), so collateral harm is possible in most decisions; R4 reports in how many decisions
harm was possible.

**Size:** 24 workloads x 12 actions x 5 reps = 1440 cells, ~25 s each → **~11–12 h**; telemetry on rep 1.
6-fold CV leaves 20 non-test workloads per fold (≥ 9 calibration workloads are needed for a workload-level
guarantee at α = 0.1). *Correction added after R4:* with the pre-specified calibration share of one third, a fold
has 7 calibration workloads, too few for the workload-level guarantee; the confirmatory campaign R5 (`../r5`)
tests it with 12 calibration workloads.

**Cost:** every term a violation ratio per window (robot breaches as a fraction of cycles),
equal weights by default; regret reported per service as well.

## 4. Harness changes needed (before launch)

1. `campaign.py`: explicit workload list (instead of a full grid); per-workload baseline queues; a base RAN
   policy merged into every cell; new workload field `bg_ul_mbps` (background uplink flow from the sensor UE
   to an unrecorded port).
2. `gen.py`: `bulk` role (constant-rate UDP).
3. `tgccs`: normalised cost option and per-service regret in `evaluate.py`; RAN catalogue with the two
   quota actions.
4. 20-cell smoke run, then launch.

## 5. Final R4 design as launched (2026-12-22 00:17), after the no-action smoke and tuning runs

Changes to §3, decided from no-action smoke/tuning cells and one action smoke on two workloads (no R4 campaign
data existed yet):

* **Radio contention from a second UE does not degrade the camera** (camera 14–16 Mbit/s with 8–24 Mbit/s
  background uplink from the sensor UE: 0 % late; the PF scheduler shares the uplink). The radio disturbance is
  therefore a **camera surge with N6 generous (40 Mbit/s)**: the camera becomes radio-limited above ~30 Mbit/s
  (28: 4 % late, 32: 100 %). Half of these workloads add an 8 Mbit/s background uplink.
* Intensities moved to where the services degrade (the steps are steep):

| Disturbance | Workloads | No-action smoke (1 run) |
|---|---|---|
| D1 N6 capacity drop | c10: N6 16/15/14; c12: N6 17/16/15 | camera late c10: 0 / 0.11 / 0.94–0.99; c12: 0.30 / 1.0 / 1.0 |
| D2 sensor burst | c10 and c12: 58 / 62 / 75 sensors | sensors 55: 0, 62: 1.0, 75: 1.0 |
| D3 camera surge (N6 24) | c10 base: 15/17/19; c12 base: 16/18/20 | 16: 0.06, 17: 0.13, 18: 0.81, 19: 0.94 |
| D4 camera surge (radio, N6 40) | 28/30/32; 26/28/30 + 8 Mbit/s background | 28: 0.04, 32: 1.0 |

* Robot (grant in base): 0.000 misses in every smoke cell. Services other than the disturbed one: healthy.
* Telemetry on reps 1–2 of `none` only (the gate reads the no-action state); ~10 h in total.
* Action smoke (c10, N6 14, camera late 0.99): realloc to camera → camera 0.11, **sensors 0 → 1.0** (collateral
  harm on a healthy service); camera rate 60 % → camera 0.00, sensors 0.005; mMTC uplink cap → camera 0.97
  (futile, the delay is in N6). At the radio-limited camera (32 Mbit/s): realloc to camera → sensors 1.0,
  camera rate → camera 0.
* Analysis settings fixed now: ε = 0.3, α = 0.1 (registry defaults, unchanged), cost weights unchanged with the
  breach term as a ratio of control cycles, 6-fold workload CV (seed unchanged), TG-CCS = top-1 certification
  without regime pruning (Proposition 1 → appendix).

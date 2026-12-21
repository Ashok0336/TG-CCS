# TG-CCS: code for the paper

"Do No Harm: Telemetry-Gated, Collateral-Safe Corrective Actions for Industrial Private 5G Networks"
(target: MDPI *Electronics*).

This folder is the home of the paper's code. It holds the parts that are new in the journal paper
(telemetry gate, predictor, conformal safety test, selector, controller, RAN control). The experiment
harness that already works stays where it is (`ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/`)
because the readiness check and the campaign runner use its paths; it moves here in one step after
the last campaign has run.

## Pipeline and where each piece lives

```
 traffic (UEs) --> telemetry taps --> segment delays --> gate --> predictor --> conformal test --> selector --> actuators
   gen.py          telem_capture.py   segments.py       [new]    model.py*      [new]             [new]        N6: OVSDB/tc (campaign.py)
   sink.py                                                       (*partial)                                    App: camera rate file
                                                                                                               RAN: E2 slice quota [new]
```

## Status

Legend: DONE = built and used for results; BUILT = code exists, not yet validated on the 5G path;
PARTIAL = first version exists, paper needs more; TODO = not built.

| # | Component | Paper section | Location | Status |
|---|---|---|---|---|
| 1 | Testbed (OAI 5G SA + RFsim, ONOS + OVS kernel datapath) | 6.1-6.3 | `ci-scripts/yaml_files/5g_rfsimulator/` | DONE (validated A1-A5, B1-B4) |
| 2 | Readiness check (25 items) | 6.2 | `industrial_traffic/testbed_ready.sh` | DONE |
| 3 | Service generators + edge sink (3GPP TS 22.104 profiles) | 3.3, 6.8 | `industrial_traffic/gen.py`, `sink.py`, `profiles.json` | DONE (camera live-rate command BUILT, not deployed to UEs) |
| 4 | KPI computation (miss ratio, survival, frames, AoI) | 4.2 | `industrial_traffic/metrics.py` | DONE |
| 5 | Counterfactual campaign runner | 6.7 | `industrial_traffic/campaign.py` | DONE (R2: 810/810 valid) |
| 6 | Application-action cells (camera rate) | 6.6-6.7 | `industrial_traffic/campaign_app.json` | RUNNING (180 runs, telemetry on rep 1) |
| 7 | Segment telemetry taps (UE, N3/GTP-U, N6, edge) | 3.2, 6.5 | `industrial_traffic/telem_capture.py`, `taps.py` | DONE (validated 2026-12-04, `results_telem_validate/`) |
| 8 | Segment delay merge + shares sigma | 3.2 | `industrial_traffic/segments.py` | DONE (matches sink delay within 0.3 ms) |
| 9 | Threshold registry (every number + its source) | 3.3, 4 | `tgccs/config/thresholds.yaml` | PARTIAL (3GPP 23.501 rows to verify) |
| 10 | Telemetry gate (segment share vs gamma) | 4.3 | `tgccs/tgccs/gate.py` | BUILT (offline needs a 'none' telemetry sweep) |
| 11 | Predictor: HTB rate sharing + KPI/AoI models | 5.1-5.2 | `tgccs/tgccs/predictor.py` (+ `model.py`) | BUILT (camera-rate action, fitted camera parameters) |
| 12 | Calibration (eta, camera d_v0/scale, splits) | 5.3 | `predictor.fit`, `evaluate.cv_folds` | BUILT |
| 13 | Regime classifier (plenty / contested / infeasible) | 5.4 | `tgccs/tgccs/regimes.py` | BUILT |
| 14 | Conformal score over certified set + safety test | 5.5 | `tgccs/tgccs/conformal.py` | BUILT (Monte Carlo test of the theorem passes) |
| 15 | TG-CCS selector (Algorithm 1) | 5.6 | `tgccs/tgccs/selector.py` | BUILT |
| 16 | Offline evaluation: regret, harm, ablations, CV, sensitivity | 7 | `tgccs/tgccs/evaluate.py`, `sweep.py` | BUILT (first results in `results_offline_cv6.md`) |
| 17 | Actuators: N6 (OVSDB/tc), application (rate), RAN (E2) | 3.4 | `tgccs/tgccs/actuators.py` | BUILT (N6 + app); RAN interface defined, implementation in session ran-feasibility |
| 18 | Live controller (closed loop) + live telemetry/KPIs | 6.7, 7 | `tgccs/tgccs/controller.py`, `live.py`, `freeze.py` | BUILT, unit-tested; first testbed run pending |
| 19 | Closed-loop scenarios (sensor burst, camera increase, RAN contention) | 6.7 | `tgccs/scenarios/*.json`, `tgccs/tgccs/scenario.py` | BUILT; runs pending |
| 20 | RAN: E2 gNB + FlexRIC + per-slice PRB quota DL/UL + proactive UL grant; RanActuator; per-slice KPM | 3.4 | `tgccs/tgccs/ran_e2.py`, `ran_kpm.py`; gNB patch on branch ran-feasibility | BUILT, verified in isolation; testbed integration pending your OK |
| 21 | 3GPP slice setup (SST 1/2/3 per service UE) | 3.1 | gNB/UE/DB configs | TODO |
| 22 | Figures | all | `paper/figures/src/` | PARTIAL (architecture, validation done) |
| 23 | Tests | - | `tgccs/tests/` | BUILT (15 unit tests) |

## RAN control: what the source tree shows (checked 2026-12-04)

The repository root is the OAI RAN source used to build the gNB. In this source:

- The E2 agent exists (`openair2/E2AP/`), with KPM and RC service models.
- The FlexRIC **slice** service model handler (`openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c`)
  is a stub: indications are filled with random data and control messages are only printed.
- The RC service model supports only "Radio Bearer Control / QoS flow mapping configuration".
- The gNB MAC scheduler (`openair2/LAYER2/NR_MAC_gNB/`) has **no slice-aware scheduling**, in either
  downlink or uplink. It stores the S-NSSAI per logical channel (`nr_mac_gNB.h`), which is the hook point.
- FlexRIC 2.0.0 is vendored at `ci-scripts/yaml_files/5g_rfsimulator/flexric/`; its slice message
  already has separate `dl` and `ul` configurations.

Consequence: RAN control in **both** directions has to be implemented by us in the gNB MAC
(a per-slice PRB quota applied in the DL and the UL pre-processor), and exposed through E2
(E2SM-RC Control Style 2, "slice-level PRB quota", following the 3GPP TS 28.541 RRMPolicyRatio
min/max/dedicated shares). Published OAI slicing work exists (downlink-focused); whether any of it covers
the uplink must be checked before we write our own.

## Running

```bash
cd tgccs
python3 -m unittest discover -s tests -v
python3 -m tgccs.evaluate ../ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_campaign_r2_3gpp/results.csv --cv 6
python3 -m tgccs.sweep ../ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_campaign_r2_3gpp/results.csv
```

## Build order

1. **Thresholds** (registry; verify the TS 23.501 rows) - 0.5 day
2. **Telemetry on the 5G path**: deploy `gen.py` + taps, validate GTP-U matching and segment sums - 1 day
3. **App-action cells**: run `campaign_app.json` (180 runs, overnight)
4. **Predictor + calibration + conformal + selector** (offline, on R2 + app data) - 3 days
5. **RAN feasibility**: build E2-enabled gNB + FlexRIC in a separate container; DL quota first, then UL - 1 day check
6. **RAN implementation**: slice quota in DL/UL MAC, E2SM-RC handler, slice setup, RAN model term - 1-3 weeks
7. **Live controller + closed-loop scenarios** - 3 days
8. **Evaluation, figures, tests, artifact packaging** - 3 days

Steps 1-4 do not depend on the RAN work and run first. The RAN work does not change the running testbed
until it is validated in its own container.

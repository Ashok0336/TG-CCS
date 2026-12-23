# Conformal Collateral-Safe Selection of Cross-Domain Corrective Actions in Industrial Private 5G Networks

Code, data and figure scripts for the article of the same title (submitted to *Electronics*, MDPI).

TG-CCS (telemetry-gated, conformal collateral-safe selection) is an edge controller for industrial private 5G. When a
service (robot motion control, camera inspection, process monitoring) nears a violation, it attributes the service's
delay to the RAN, the UPF or the N6 segment from per-packet timestamps, predicts the effect of every candidate action
(per-slice RAN policy over O-RAN E2, N6 queue reallocation, head-drop of stale updates, camera rate adaptation,
combinations, no action) on all services, and uses a simultaneous conformal test so that the selected action degrades
no other service beyond its tolerance with probability at least 1 - alpha. The article compares it with a per-action
conformal check, a model without safety test, a learned k-NN policy and the intuitive rule.

## Contents

| Path | What it is |
|---|---|
| `tgccs/tgccs/` | TG-CCS: calibrated predictor, telemetry gate, conformal calibration, selector, offline evaluation (`r4_analysis.py`), live controller |
| `tgccs/tests/` | Unit tests (47), including Monte-Carlo checks of the conformal guarantee |
| `tgccs/config/` | Frozen models: `frozen_model_r4.json` (epsilon 0.3, alpha 0.1) and `frozen_model_r4_e04_a02.json` (epsilon 0.4, alpha 0.2), with per-action margins for the per-action baseline |
| `tgccs/results_r4/`, `tgccs/results_r5/`, `tgccs/results_closed_loop_r4.md` | Result reports behind every number of the Results section |
| `data/r4/` | Counterfactual campaign R4 (24 workloads x 12 actions x 5 repetitions = 1440 runs, healthy start), per-segment telemetry summaries, design (`DESIGN.md`) |
| `data/r5/` | Confirmatory campaign R5 (12 new workloads, 432 runs) and its pre-registration (`PREREGISTRATION.md`) |
| `data/closed_loop_r4/` | Live closed-loop runs (4 scenarios x 6 policies x 3 repetitions, per-second KPIs and decisions); `data/closed_loop_r4.tar.xz` adds the raw arrival logs |
| `data/earlier_campaigns/` | Campaigns of the first version of the article (R2, R3-RAN, R3 grid, R3 closed loop), kept for transparency; see its README for why they were superseded and what is still used |
| `data/baseline_3gpp/` | Uncongested baseline against the 3GPP-derived requirements (first version) |
| `data/qos_validation/` | Enforcement-path validation (OVS userspace vs kernel datapath, N6 limit on/lifted) |
| `testbed/industrial_traffic/` | 3GPP TS 22.104 traffic generators, edge sink, KPI computation, telemetry capture, campaign drivers (`campaign_r4.py` with `campaign_r4.json` / `campaign_r5.json`) and watchdogs |
| `testbed/ran/` | RAN control plane: FlexRIC xApps (slice control and per-slice KPM), RAN controller, deployment scripts and configurations |
| `testbed/qos_validation/` | Scripts of the N6 enforcement validation |
| `patches/` | Changes to OpenAirInterface (per-slice PRB quotas and proactive uplink grants in the gNB MAC scheduler, E2 slice control, KPM fixes) and FlexRIC fixes, as patches against the base commit in `patches/oai_base_commit.txt` |
| `paper/figures/src/` | Scripts that produce every figure of the paper from the data above; `paper/figures/*.pdf` are the outputs |

## Quick start (analysis and figures, no testbed needed)

```bash
pip install -r requirements.txt
bash setup_paths.sh                      # links data/ into the paths the scripts expect
cd tgccs && python3 -m unittest discover -s tests    # 47 tests
```

## Reproducing the results

Run from `tgccs/` with `export TGCCS_CAMPAIGN=r4`.
`R4=../ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r4_2026-12-22`,
`R5=../ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r5_2026-12-22`.

| Paper item | Command |
|---|---|
| RQ1-RQ5 on R4 (harm, domain, gate, accuracy, decision quality, coverage, sweep, stress), 6-fold CV with the pre-specified calibration share 1/3 | `python3 -m tgccs.r4_analysis $R4 --out results_r4/r4_report.md --json results_r4/r4_report.json` |
| Workload-level coverage with calibration share 1/2 (post hoc, labelled as such) | `python3 -m tgccs.r4_analysis $R4 --quick --cal-frac 0.5 --out results_r4/r4_report_cal050_posthoc.md` |
| Confirmatory test on R5 (models fitted and calibrated on R4 only) | `python3 -m tgccs.r4_analysis $R5 --train-run-dir $R4 --cal-frac 0.5 --quick --out results_r5/r5_report.md --json results_r5/r5_report.json` |
| Frozen models used in closed loop | `python3 -m tgccs.freeze $R4/results.csv --run-dir $R4 --out config/frozen_model_r4.json` (and `--epsilon 0.4 --alpha 0.2 --out config/frozen_model_r4_e04_a02.json`) |
| Closed loop (RQ6, needs the testbed) | `python3 -m tgccs.closed_loop_campaign --reps 3 --out results_closed_loop_r4` |

Figures: `cd paper/figures/src && for f in fig_*.py; do TGCCS_CAMPAIGN=r4 python3 $f; done` (outputs to
`paper/figures/`, without PDF/PNG metadata). The scripts of figures from the first version (`fig_grid.py`,
`fig_tradeoff.py`, `fig_stress.py`, `fig_gate_robust.py`, `fig_accuracy.py`, `fig_method.py`) read the earlier
campaigns; the analysis modules for those campaigns (`evaluate`, `rq_analysis`, `grid`, `sweep`, `stress`) run
without `TGCCS_CAMPAIGN`.

## Testbed

The measurements were taken on a single-host prototype: OpenAirInterface 5G core v2.1.9, OAI gNB and NR UEs with the
RF simulator, FlexRIC 2.0.0, ONOS 3.0.0 and Open vSwitch 2.17 (kernel datapath) on Ubuntu 24.04. To rebuild it, apply
the patches in `patches/` to the OAI tree at the base commit, build the images with `testbed/ran/build_images.sh`,
deploy with `testbed/ran/deploy_ran.sh`, check readiness with `testbed/industrial_traffic/testbed_ready.sh`
(set `TESTBED_DIR`) and run the campaigns with `testbed/industrial_traffic/r4_watchdog.sh` and `r5_watchdog.sh`
(`PROFILES_JSON=profiles_ran_slices.json`). Container images and the full raw packet captures are not included because of their size.

## Citation

If you use this code or data, please cite the article (citation to be added after publication).

## License

MIT License (see `LICENSE`). The files in `patches/` modify OpenAirInterface and FlexRIC and are not covered by the MIT
License; they are subject to the licences of those projects (OAI Public License v1.1 and the FlexRIC licence, respectively).

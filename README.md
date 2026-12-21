# TG-CCS: Telemetry-Gated, Conformal Collateral-Safe Selection of Cross-Domain Corrective Actions in Industrial Private 5G Networks

Code, data and figure scripts for the article of the same title (submitted to *Electronics*, MDPI).

TG-CCS is an edge controller for industrial private 5G. When a service (robot motion control, camera inspection,
process monitoring) nears a violation, it attributes the service's delay to the RAN, the UPF or the N6 segment from
per-packet timestamps, predicts the effect of every candidate action (per-slice RAN policy over O-RAN E2, N6 queue
reallocation, head-drop of stale updates, camera rate adaptation, combinations, no action) on all services, and uses a
simultaneous conformal test so that the selected action degrades no other service beyond its tolerance with
probability at least 1 - alpha.

## Contents

| Path | What it is |
|---|---|
| `tgccs/tgccs/` | TG-CCS: calibrated predictor, telemetry gate, conformal calibration, selector, offline evaluation, statistics, live controller |
| `tgccs/tests/` | Unit tests (47), including Monte-Carlo checks of the conformal guarantee |
| `tgccs/config/` | Frozen models used in the paper (`frozen_model_r3_ran.json` is the closed-loop model, q = 0.27) |
| `tgccs/results_*.md/json` | Result tables reported in the paper |
| `data/r2_n6/` | Counterfactual campaign R2 (N6 and application actions, 990 runs) |
| `data/r3_ran/` | Counterfactual campaign R3-RAN (19 actions, 1710 runs) and per-segment telemetry summaries |
| `data/r3_ran_grid/` | RAN action-level grid (300 runs) |
| `data/baseline_3gpp/` | Uncongested baseline against the 3GPP-derived requirements |
| `data/closed_loop_r3.tar.xz` | Closed-loop runs (75 runs, per-second KPIs and decisions); extracted by `setup_paths.sh` |
| `data/qos_validation/` | Enforcement-path validation (OVS userspace vs kernel datapath, N6 limit on/lifted) |
| `testbed/industrial_traffic/` | 3GPP TS 22.104 traffic generators, edge sink, KPI computation, telemetry capture, campaign driver and configurations |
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

Run from `tgccs/`. `R3=../ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_2026-12-13`,
`R2=../ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_campaign_r2_3gpp`.

| Paper item | Command |
|---|---|
| Decision quality, fixed split (Table "Decision quality", RQ5) | `python3 -m tgccs.evaluate $R3/results.csv --actions ran --telemetry $R3/telemetry --json results_r3_ran_fixedsplit.json` |
| Decision quality, 6-fold CV (RQ5) and ablations (RQ6) | `python3 -m tgccs.evaluate $R3/results.csv --actions ran --telemetry $R3/telemetry --cv 6 --json results_r3_ran_cv6.json` |
| Same on R2 | `python3 -m tgccs.evaluate $R2/results.csv --cv 6` (and without `--cv` for the fixed split) |
| RQ1-RQ4 (harm, domain, regimes, accuracy) | `python3 -m tgccs.rq_analysis $R3/results.csv --telemetry $R3/telemetry --eval-json results_r3_ran_cv6.json` |
| RAN action levels (grid) | `python3 -m tgccs.grid $R3/results.csv ../ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_grid_2026-12-11/results.csv` |
| Tolerance / risk-level sweep | `python3 -m tgccs.sweep $R3/results.csv --cv 6 --actions ran` |
| Degraded predictors | `python3 -m tgccs.stress $R3/results.csv --cv 6 --actions ran` |
| Cost-weight sensitivity (R2) | `python3 -m tgccs.sensitivity $R2/results.csv --cv 6` |
| Gate robustness to clock offsets | `python3 -m tgccs.gate_robustness $R3/telemetry` |
| Closed loop (RQ7) | `python3 -m tgccs.closed_loop_analysis results_closed_loop_r3` |
| Window-level camera variability (price of the guarantee) | `python3 -m tgccs.window_noise $R3/results.csv` |
| Frozen model used in closed loop | `python3 -m tgccs.freeze $R3/results.csv --top-k 1 --out config/frozen_model_r3_ran.json` |

Figures: `cd paper/figures/src && for f in fig_*.py; do python3 $f; done` (outputs to `paper/figures/`, without
PDF/PNG metadata).

## Testbed

The measurements were taken on a single-host prototype: OpenAirInterface 5G core v2.1.9, OAI gNB and NR UEs with the
RF simulator, FlexRIC 2.0.0, ONOS 3.0.0 and Open vSwitch 2.17 (kernel datapath) on Ubuntu 24.04. To rebuild it, apply
the patches in `patches/` to the OAI tree at the base commit, build the images with `testbed/ran/build_images.sh`,
deploy with `testbed/ran/deploy_ran.sh`, check readiness with `testbed/industrial_traffic/testbed_ready.sh`
(set `TESTBED_DIR`) and run campaigns with `testbed/industrial_traffic/campaign.py` and the `campaign_*.json`
configurations. Container images and the full raw packet captures are not included because of their size.

## Citation

If you use this code or data, please cite the article (citation to be added after publication).

## License

MIT License (see `LICENSE`). The files in `patches/` modify OpenAirInterface and FlexRIC and are not covered by the MIT
License; they are subject to the licences of those projects (OAI Public License v1.1 and the FlexRIC licence, respectively).

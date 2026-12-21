# RAN observation and control for TG-CCS (FlexRIC / O-RAN E2)

TG-CCS observes the RAN per slice (E2SM-KPM) and acts on it (per-slice PRB quota DL/UL, per-slice proactive UL
grant) through one long-running xApp, next to its N6 and camera actions.

```
TG-CCS ── RanActuator ──┐                                     ┌─ nr_slice_quota.c ─ pf_dl / pf_ul (MAC)
          (actions)      ├─ UDP 7000 ─ slice-ctrl xApp ─ E42 ─ nearRT-RIC ─ E2 ─ gNB
TG-CCS ── XappSliceKpm ─┘   (control + KPM, one process)                   └─ ran_func_slice.c / ran_func_kpm.c
          (observation)
```

## Files

| Path | What |
|---|---|
| `ue_slices.yaml` | single source of truth: slices (SST/SD/DNN/pool), which UE is in which slice, QoS, service KPI targets, start-up RAN policies, images, RIC/xApp addresses |
| `gen_ran_configs.py` | reads `ue_slices.yaml` + the live testbed files (read-only) → `gen/`: gNB config (SST 1/2/3 + e2_agent), CN config + diff (per-UE slices), compose overlay (images, UE slice options, RIC, xApp with `SQ_KPM`), `services_ran.json` |
| `ran_gnb_flexric.patch` | all C changes (OAI gNB: slice quota, proactive UL grant, real slice SM, 2 KPM fixes; FlexRIC: EINTR fixes) |
| `docker/` + `build_images.sh` | `ranfeas-oai-e2:dev` (E2 build), `:proto` (+ patch, xApps), drop-ins `oai-gnb:e2-slicequota`, `oai-nr-ue:e2-slicequota` |
| `xapp/xapp_slice_quota.c` | the xApp: server mode (`SQ_SERVER_PORT`): `set/del/assoc/get/kpm/ping`; `SQ_KPM` = per-slice KPM subscriptions kept for its lifetime |
| `tgccs/tgccs_ran_actuator.py` | `RanActuator`: `set_quota`, `set_ul_grant`, `apply(ran tuples)`, `clear`, `state`, `ue_slices` (~0.05 s incl. gNB confirmation) |
| `tgccs/tgccs_ran_kpm.py` | `XappSliceKpm` (KPM from the xApp, preferred) and `SliceKpm` (one KPM xApp container per slice, fallback) |
| `tgccs/tgccs_harness_ran_ready.patch` | for the TG-CCS package + harness: RAN+N6 combinations, gate, robustness, `--ran-kpm`, env parameterization (`testbed_env.py`), hidden setup in `testbed_ready.sh`, `profiles_ran_slices.json`, `campaign_ran_smoke.json`, `campaign_r3_ran.json` |
| `ran_ctl.py` | operator CLI: `ping/get/ues/health/quota/grant/apply/clear` |
| `deploy_ran.sh` / `rollback_ran.sh` | switch the testbed to RAN control and back; **dry-run unless `--apply`** |
| `restart_ran_control.sh` | recover the RAN control plane (safe order) when `ran_ctl.py health` fails |
| `tests/run_tests.sh` | slice budget logic (C) + actuator/KPM (Python, offline) |

## Running experiments (after the user's go-ahead to deploy)

```
./build_images.sh 8                          # once
./deploy_ran.sh                              # review the dry run, then:  ./deploy_ran.sh --apply
export PROFILES_JSON=<harness>/profiles_ran_slices.json       # UE addresses from the slice pools ("auto")
<harness>/testbed_ready.sh --repair          # 33 checks incl. python3/taps/gen/sink deployment, slice pools
./ran_ctl.py health                          # xApp + fresh gNB slice reports
python3 campaign.py campaign_ran_smoke.json <out>      # ~35 min check, then campaign_r3_ran.json (~12 h)
python -m tgccs.freeze <out>/results.csv --with-ran    # calibrates the RAN actions (selectable only then)
python -m tgccs.scenario scenarios/<s>.json --ran-xapp 192.168.71.171:7000 --ran-kpm
```

## Operational rules (FlexRIC 2.0.0) learned on the replica

1. One long-lived xApp for control **and** observation. Short-lived xApps that subscribe/unsubscribe leave
   subscriptions in the RIC that keep failing (`xApp N disconnected!`) and stall new subscriptions/controls.
2. Slice SM periods: only `1_ms|2_ms|5_ms|10_ms` (anything else silently becomes 0 and floods E2).
3. Restart order: xApp, UEs, gNB, RIC down; RIC, gNB (wait E2 setup), UEs one by one, xApp up
   (`restart_ran_control.sh`). A RIC-only restart does not recover: the gNB's E2 agent does not re-register.
4. UEs and gNB must come from the same build (RF simulator wire format changed since the Feb-2026 images).
5. UE addresses are not stable across UE re-creation (SMF does not release them): use `"src_ip": "auto"`.
6. The UPF and Ext-DN images lack python3; `testbed_ready.sh --repair` installs it (taps + sink need it).
7. `docker stop` gives an xApp 15 s to unsubscribe (SIGTERM handler); never `-t 3`.

## Verified on the isolated full replica (rr- stack, 2026-12-07)

Readiness 33/33; all 19 campaign actions (N6, application, RAN, RAN+N6) with telemetry taps; live closed loop
48/48 windows with per-slice KPM, RAN actions applied in ~52 ms, E2 healthy afterwards. Not yet on the testbed.

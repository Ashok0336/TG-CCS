#!/usr/bin/env python3
"""Closed-loop scenario runner (paper Sec. 6.7, "closed-loop runs").

  python -m tgccs.scenario scenarios/sensor_burst.json --policies none rule tgccs --reps 3 --out results_closed_loop

A scenario starts the three services on a base workload and changes the load during the run (events).
For each policy the live controller runs in-process alongside; the edge sink records every arrival.
Outputs per run: raw sink records, the controller's per-window log, KPIs over the whole run and per second.

Events:
  {"t": 20, "type": "sensors", "n": 50, "duration": 30}     extra sensors (ids from 1000) on the gateway UE
  {"t": 20, "type": "camera_rate", "mbps": 30}              the camera's nominal rate changes (load change)
  {"t": 20, "type": "parent", "mbps": 14}                   the N6 capacity drops (R4); the current action is
                                                            re-installed relative to the new capacity
"""
import argparse, importlib.util, json, subprocess, sys, threading, time
from pathlib import Path

from .config import HARNESS, ROOT
from .freeze import load_frozen
from .actuators import Actuators
from .controller import Controller
from .live import LiveTelemetry

_spec = importlib.util.spec_from_file_location("testbed_env", HARNESS / "testbed_env.py")
TE = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(TE)   # names/profiles, env-overridable
PROF = TE.load_profiles()["services"]
DST, EDN = TE.DST, TE.EDN


def _metrics():
    spec = importlib.util.spec_from_file_location("harness_metrics", HARNESS / "metrics.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def sh(cmd, check=True, timeout=120):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd}: {r.stderr.strip()}")
    return r.stdout.strip()


def kpis(raw, lo, hi, n_base):
    m = _metrics()
    sids = sorted({r[1] for r in raw["sensors"] if lo <= r[3] <= hi}) or list(range(n_base))
    sc = dict(PROF["process_sensors"]); sc["sensor_ids"] = sids
    c = m.control_kpis(raw["control"], PROF["motion_control"], lo, hi)
    v = m.camera_kpis(raw["camera"], PROF["camera_inspection"], lo, hi)
    s = m.sensor_kpis(raw["sensors"], sc, lo, hi)
    return {"control_miss": c["deadline_miss_ratio"], "control_breaches": c["survival_breaches"],
            "camera_late": v["late_or_incomplete_ratio"], "sensors_viol": s["freshness_violation_ratio"],
            "aoi_mean_ms": s["aoi_mean_ms"], "n_sensors": len(sids)}


def run_once(sc, policy, frozen, pred, outdir, tag, dry_run=False, ran=None):
    """ran: optional {"xapp": "host:port", "kpm_network": net, "kpm_conf": path, "kpm_image": image}"""
    ran = ran or {}
    dur = sc["duration"]
    act = Actuators(sc["camera_mbps"], dry_run=dry_run, ran_xapp=ran.get("xapp"))
    act.reset()                                            # base configuration, no rate command
    base_w = {"camera_mbps": sc["camera_mbps"], "n_sensors": sc["n_sensors"], "parent_mbps": sc["parent_mbps"]}
    act.n6._campaign.apply_cell(base_w, {}) if not dry_run else None
    time.sleep(1.5)
    sh(f"docker exec -d {EDN} python3 /tmp/sink.py {dur + 4} /tmp/{tag}.json 5201,5202,5203")
    time.sleep(1)
    ctl = Controller(policy, frozen, pred, act, sc["parent_mbps"], sc["camera_mbps"], hold=sc.get("hold", 3))
    kpm = None
    if ran.get("kpm"):                       # per-slice KPM from the slice-ctrl xApp (SQ_KPM): no extra xApps
        from .ran_kpm import XappSliceKpm
        kpm = XappSliceKpm(ran.get("xapp") or "192.168.71.171:7000")
    elif ran.get("kpm_network"):             # fallback: one KPM xApp container per slice
        from .ran_kpm import SliceKpm
        kpm = SliceKpm(ran["kpm_network"], ran["kpm_conf"], image=ran.get("kpm_image", "oai-gnb:e2-slicequota"))
    tel = LiveTelemetry(ran_kpm=kpm); tel.start(dur + 3)
    c, v, s = PROF["motion_control"], PROF["camera_inspection"], PROF["process_sensors"]
    t_start = time.time()
    procs = [subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for cmd in (
        f"docker exec {c['ue']} python3 /tmp/gen.py control {c['src_ip']} {DST} {c['port']} {dur} {c['cycle_ms']} {c['payload_bytes']}",
        f"docker exec {v['ue']} python3 /tmp/gen.py camera {v['src_ip']} {DST} {v['port']} {dur} {v['fps']} {sc['camera_mbps']} {v['fragment_bytes']}",
        f"docker exec {s['ue']} python3 /tmp/gen.py sensors {s['src_ip']} {DST} {s['port']} {dur} {sc['n_sensors']} {s['update_hz_per_sensor']} {s['payload_bytes']}")]
    events = sorted(sc.get("events", []), key=lambda e: e["t"])
    log, ev_log = [], []

    def control_loop():
        W, grace = sc.get("window", 1.0), 0.3
        time.sleep(W + grace + 1.0); i = 0
        while time.time() - t_start < dur:
            t1 = time.time() - grace
            k = tel.window(t1 - W, t1)
            try:
                d, lat = ctl.step(k, i)
            except Exception as e:               # a failed step must not end the closed loop
                d, lat = {"action": ctl.current, "reason": f"step error: {e!r}"[:200]}, None
            log.append({"i": i, "t": round(t1 - t_start, 3), "y": k["y"], "breaches": k["breaches"], "shares": k["shares"],
                        "load": k["load"], "ran": k.get("ran", {}), "decision": d, "actuation": lat}); i += 1
            time.sleep(max(0.0, t_start + 1.0 + W + grace + W * i - time.time()))

    th = threading.Thread(target=control_loop, daemon=True); th.start()
    for e in events:
        time.sleep(max(0.0, t_start + e["t"] - time.time()))
        if e["type"] == "sensors":
            procs.append(subprocess.Popen(
                f"docker exec {s['ue']} python3 /tmp/gen.py sensors {s['src_ip']} {DST} {s['port']} {e['duration']} {e['n']} "
                f"{s['update_hz_per_sensor']} {s['payload_bytes']} 1000", shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
        elif e["type"] == "parent":
            from .data import Workload
            ctl.parent = e["mbps"]
            act.n6.apply(Workload(float(ctl.nominal), int(sc["n_sensors"]), float(e["mbps"])), ctl.current)
        elif e["type"] == "camera_rate":
            from .actions import CATALOGUE
            act.nominal = ctl.nominal = e["mbps"]
            act.app.set_rate(e["mbps"] * CATALOGUE[ctl.current].cam_rate_factor)
        ev_log.append({"t": round(time.time() - t_start, 3), **e})
    for p in procs:
        p.communicate(timeout=dur + 60)
    th.join(timeout=10); tel.stop()
    time.sleep(4)
    raw_path = outdir / f"{tag}.json"
    sh(f"docker cp {EDN}:/tmp/{tag}.json {raw_path}"); sh(f"docker exec {EDN} rm -f /tmp/{tag}.json", check=False)
    act.reset()
    raw = json.loads(raw_path.read_text())
    lo, hi = 3.0, dur - 1.0
    series = [{"t": t, **kpis(raw, t, t + 1.0, sc["n_sensors"])} for t in range(int(lo), int(hi))]
    res = {"tag": tag, "policy": policy, "scenario": sc["name"], "events": ev_log, "overall": kpis(raw, lo, hi, sc["n_sensors"]),
           "series": series, "controller": log,
           "actions": [{"t": r["t"], "action": r["decision"]["action"], "latency": r["actuation"]} for r in log if r["actuation"]]}
    (outdir / f"{tag}_result.json").write_text(json.dumps(res, indent=1))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario"); ap.add_argument("--policies", nargs="+", default=["none", "rule", "tgccs"])
    ap.add_argument("--reps", type=int, default=1); ap.add_argument("--out", default=str(ROOT / "results_closed_loop"))
    ap.add_argument("--model")
    ap.add_argument("--ran-xapp", help="enable RAN actions: slice-ctrl xApp HOST:PORT")
    ap.add_argument("--ran-kpm", action="store_true", help="observe the RAN: per-slice E2SM-KPM from the --ran-xapp server (preferred)")
    ap.add_argument("--ran-kpm-network", help="fallback: KPM xApp containers on this docker network (churn-prone)")
    ap.add_argument("--ran-kpm-conf", help="flexric.conf for the KPM xApps")
    ap.add_argument("--ran-kpm-image", default="oai-gnb:e2-slicequota")
    a = ap.parse_args()
    sc = json.loads(Path(a.scenario).read_text())
    if a.ran_xapp:
        from .actions import enable_ran_actions
        enable_ran_actions()      # applicable; selected only if calibrated in the frozen model
    frozen, pred = load_frozen(a.model)
    ran = {"xapp": a.ran_xapp, "kpm": a.ran_kpm, "kpm_network": a.ran_kpm_network, "kpm_conf": a.ran_kpm_conf,
           "kpm_image": a.ran_kpm_image}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for rep in range(1, a.reps + 1):
        for pol in a.policies:
            tag = f"{sc['name']}_{pol}_r{rep}"
            r = run_once(sc, pol, frozen, pred, out, tag, ran=ran)
            print(json.dumps({"tag": tag, "overall": r["overall"], "actions": r["actions"]}), flush=True)


if __name__ == "__main__":
    main()

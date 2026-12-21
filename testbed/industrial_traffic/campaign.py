#!/usr/bin/env python3
"""Counterfactual campaign runner (runs on the host).

  campaign.py <campaign.json> <outdir> [--limit N] [--dry-run]

For every (workload, action, repetition) cell, in a seeded random order:
  1. health check (every `health_every` cells and after any failure): br-n6 datapath=system,
     controller connected, >=3 set_queue rules, UEs have PDU addresses, UE->Ext-DN ping OK
  2. apply the base N6 profile for the workload, then the action
  3. run control + camera + sensors concurrently for duration_s; sink in the Ext-DN
  4. compute KPIs over the fixed window (metrics.py) and append one row to results.csv
Resumable: cells already present in results.csv with status=ok are skipped.
A failed cell is retried once; a second failure is recorded with status=failed (never silently dropped).
The N6 baseline profile is restored at the end (and on Ctrl-C).
"""
import argparse, csv, itertools, json, os, random, subprocess, sys, time
from pathlib import Path
import taps

# RAN actions over E2 (FlexRIC slice-ctrl xApp): per-slice PRB quota DL/UL + per-slice proactive UL grant.
# Enabled when the campaign config has "ran": {"xapp": "<host>:<port>"}. An action's "ran" value has the
# TG-CCS catalogue format [[sst, "dl"|"ul"|"both", min, max, ded(, grant_period_slots, grant_prb)], ...].
# tgccs_ran_actuator.py is looked up next to this file or in $RAN_ACTUATOR_DIR.
sys.path.insert(0, os.environ.get("RAN_ACTUATOR_DIR", str(Path(__file__).resolve().parent)))
try:
    from tgccs_ran_actuator import RanActuator
except ImportError:
    RanActuator = None
RAN = None   # set in main() if the config enables it

HERE = Path(__file__).resolve().parent
import testbed_env as te          # container names / edge address / profiles (env-overridable)
PROFILES = te.load_profiles()["services"]
DST, EDN = te.DST, te.EDN
UES = {s["ue"]: s["src_ip"] for s in PROFILES.values()}
FIELDS = ["tag", "status", "attempt", "camera_mbps", "cam_sent_mbps", "n_sensors", "sensor_mbps", "parent_mbps", "action", "rep",
          "q1_min", "q1_max", "q3_min", "q3_max", "q3_leaf", "ctrl_rx", "cam_rx", "ctrl_miss", "ctrl_breaches", "ctrl_p50_ms", "ctrl_p99_ms",
          "cam_late", "cam_p50_ms", "cam_p95_ms", "cam_surv", "aoi_mean_ms", "aoi_p95_ms", "fresh_viol", "sens_surv", "sens_rx",
          "q0_mb", "q1_mb", "q2_mb", "q3_mb", "ran", "ran_s", "ran_ues", "gen", "time"]

BASELINE = {"parent": 120000000, "q": {1: (50000000, 100000000), 2: (10000000, 20000000), 3: (1000000, 5000000)}}

def sh(cmd, check=True, timeout=120):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"cmd failed ({r.returncode}): {cmd}\n{r.stderr.strip()}")
    return r.stdout.strip()

def ovs(args, check=True):
    return sh(f"docker exec {te.OVS} {args}", check=check)

def qos_ids():
    q = ovs("ovs-vsctl get port v-edn-host qos")
    return q, {i: ovs(f"ovs-vsctl get qos {q} queues:{i}") for i in (1, 2, 3)}

def set_profile(parent, queues, leaf_limit=None, priorities=None):
    q, ids = qos_ids()
    parts = [f"set qos {q} other_config:max-rate={parent}"]
    for i, (mn, mx) in queues.items():
        parts.append(f"set queue {ids[i]} other_config:min-rate={int(mn)} other_config:max-rate={int(mx)}")
        if priorities and i in priorities:
            parts.append(f"set queue {ids[i]} other_config:priority={priorities[i]}")
        elif not priorities:
            parts.append(f"remove queue {ids[i]} other_config priority")
    ovs("ovs-vsctl " + " -- ".join(parts))
    ovs("tc qdisc del dev v-edn-host parent 1:4", check=False)
    if leaf_limit:
        time.sleep(0.5)
        ovs(f"tc qdisc add dev v-edn-host parent 1:4 handle 40: pfifo_head_drop limit {int(leaf_limit)}")

def apply_cell(wl, action):
    parent = int(wl["parent_mbps"] * 1e6)
    q = {1: [parent - 4000000, parent - 1000000], 2: [1000000, 2000000], 3: [1000000, 2000000]}
    if "q1_delta" in action:
        q[1] = [q[1][0] + action["q1_delta"][0], q[1][1] + action["q1_delta"][1]]
    if "q3" in action:
        q[3] = list(action["q3"])
    q[1] = [max(1000000, q[1][0]), max(2000000, q[1][1])]
    set_profile(parent, q, action.get("q3_leaf"), priorities={1: 1, 2: 0, 3: 1})
    return q

def restore_baseline():
    set_profile(BASELINE["parent"], BASELINE["q"])
    if RAN is not None:
        RAN.clear()

def apply_ran(action):
    """every cell sets the RAN state explicitly (absolute, like the N6 part): the action's "ran" policy,
    or none (stock scheduler) so a RAN action never leaks into the next cell. The actuator verifies
    that the gNB echoes the installed policy."""
    if RAN is None:
        if action.get("ran"):
            raise RuntimeError("action has a 'ran' key but the campaign config has no 'ran' section")
        return "", "", ""
    dt = RAN.apply(action.get("ran"))
    ues = RAN.ue_slices()                 # rnti -> (dl SST, ul SST) resolved by the gNB from S-NSSAI
    return json.dumps(action.get("ran") or []), round(dt, 3), json.dumps(ues, sort_keys=True)

def health():
    problems = []
    if ovs("ovs-vsctl get bridge br-n6 datapath_type", check=False) != "system":
        problems.append("datapath")
    if ovs("ovs-vsctl get controller br-n6 is_connected", check=False) != "true":
        problems.append("controller")
    if int(sh(f"docker exec {te.OVS} ovs-ofctl -O OpenFlow13 dump-flows br-n6 | grep -c set_queue", check=False) or 0) < 3:
        problems.append("slice_rules")
    if RAN is not None and not RAN.ping():
        problems.append("ran_xapp")
    for ue, ip in UES.items():
        if ip not in sh(f"docker exec {ue} ip -br addr show oaitun_ue1", check=False):
            problems.append(f"pdu:{ue}")
        elif "0% packet loss" not in sh(f"docker exec {ue} ping -I oaitun_ue1 -c 2 -W 2 {DST}", check=False):
            problems.append(f"ping:{ue}")
    return problems

def qstats():
    out = ovs("ovs-ofctl -O OpenFlow13 queue-stats br-n6")
    res = {}
    for line in out.splitlines():
        if "queue" in line and "bytes=" in line:
            qid = line.split("queue")[1].split(":")[0].strip()
            res[qid] = int(line.split("bytes=")[1].split(",")[0])
    return res

def run_cell(cfg, wl, action_name, action, rep, rawdir):
    tag = f"cam{wl['camera_mbps']}_s{wl['n_sensors']}_p{wl['parent_mbps']}_{action_name}_r{rep}"
    q = apply_cell(wl, action)
    ran_json, ran_s, ran_ues = apply_ran(action)
    time.sleep(1.5)
    dur = cfg["duration_s"]; lo, hi = cfg["window_s"]
    q0 = qstats()
    cam_mbps = round(wl["camera_mbps"] * action.get("cam_rate_factor", 1.0), 3)   # application action (static cell)
    sh(f"docker exec {PROFILES['camera_inspection']['ue']} rm -f /tmp/camera_rate_mbps", check=False)  # no stale live command
    telem = rep in cfg.get("telemetry_reps", [])           # segment telemetry taps for this repetition
    th = taps.start(tag, dur + 3) if telem else None
    sh(f"docker exec -d {EDN} python3 /tmp/sink.py {dur + 4} /tmp/{tag}.json 5201,5202,5203")
    time.sleep(1)
    c = PROFILES["motion_control"]; v = PROFILES["camera_inspection"]; s = PROFILES["process_sensors"]
    procs = [
        subprocess.Popen(f"docker exec {c['ue']} python3 /tmp/gen.py control {c['src_ip']} {DST} {c['port']} {dur} {c['cycle_ms']} {c['payload_bytes']}", shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True),
        subprocess.Popen(f"docker exec {v['ue']} python3 /tmp/gen.py camera {v['src_ip']} {DST} {v['port']} {dur} {v['fps']} {cam_mbps} {v['fragment_bytes']}", shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True),
        subprocess.Popen(f"docker exec {s['ue']} python3 /tmp/gen.py sensors {s['src_ip']} {DST} {s['port']} {dur} {wl['n_sensors']} {s['update_hz_per_sensor']} {s['payload_bytes']}", shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True),
    ]
    gen_out = [p.communicate(timeout=dur + 60)[0].strip() for p in procs]
    if any(p.returncode != 0 for p in procs):
        raise RuntimeError(f"generator failed: {gen_out}")
    time.sleep(4)
    q1 = qstats()
    raw = rawdir / f"{tag}.json"
    if th is not None:
        tdir = rawdir.parent / "telemetry"
        f = taps.collect(th, tdir)
        if all(k in f for k in ("UE", "N3", "N6", "E")):
            sh(f"python3 {HERE / 'segments.py'} {f['UE']} {f['N3']} {f['N6']} {f['E']} --out {tdir / (tag + '_segments.json')}", check=False, timeout=300)
    sh(f"docker cp {EDN}:/tmp/{tag}.json {raw}")
    sh(f"docker exec {EDN} rm -f /tmp/{tag}.json", check=False)
    prof = te.load_profiles()
    prof["services"]["process_sensors"]["n_sensors"] = wl["n_sensors"]
    tmp_prof = rawdir / "_profile_tmp.json"; tmp_prof.write_text(json.dumps(prof))
    k = json.loads(sh(f"python3 {HERE / 'metrics.py'} {raw} {tmp_prof} {lo} {hi}"))
    mc, cam, sen = k["motion_control"], k["camera_inspection"], k["process_sensors"]
    return {
        "tag": tag, "camera_mbps": wl["camera_mbps"], "cam_sent_mbps": cam_mbps, "n_sensors": wl["n_sensors"],
        "sensor_mbps": round(wl["n_sensors"] * s["update_hz_per_sensor"] * s["payload_bytes"] * 8 / 1e6, 2),
        "parent_mbps": wl["parent_mbps"], "action": action_name, "rep": rep,
        "q1_min": q[1][0], "q1_max": q[1][1], "q3_min": q[3][0], "q3_max": q[3][1], "q3_leaf": action.get("q3_leaf", ""),
        "ctrl_rx": mc.get("received", 0), "cam_rx": cam.get("fragments_received", 0),
        "ctrl_miss": mc["deadline_miss_ratio"], "ctrl_breaches": mc["survival_breaches"],
        "ctrl_p50_ms": mc.get("delay_p50_ms"), "ctrl_p99_ms": mc.get("delay_p99_ms"),
        "cam_late": cam["late_or_incomplete_ratio"], "cam_p50_ms": cam["frame_latency_p50_ms"], "cam_p95_ms": cam["frame_latency_p95_ms"], "cam_surv": cam.get("survival_breaches"),
        "aoi_mean_ms": sen["aoi_mean_ms"], "aoi_p95_ms": sen["aoi_p95_ms"], "fresh_viol": sen["freshness_violation_ratio"],
        "sens_surv": sen.get("survival_breach_ratio"),
        "sens_rx": sen["updates_received"],
        "q1_mb": round((q1.get("1", 0) - q0.get("1", 0)) / 1e6, 3), "q2_mb": round((q1.get("2", 0) - q0.get("2", 0)) / 1e6, 3),
        "q3_mb": round((q1.get("3", 0) - q0.get("3", 0)) / 1e6, 3), "q0_mb": round((q1.get("0", 0) - q0.get("0", 0)) / 1e6, 3),
        "ran": ran_json, "ran_s": ran_s, "ran_ues": ran_ues,
        "gen": " | ".join(gen_out), "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("outdir")
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text())
    global RAN
    if cfg.get("ran"):
        if RanActuator is None:
            sys.exit("config has a 'ran' section but tgccs_ran_actuator.py was not found (set RAN_ACTUATOR_DIR)")
        RAN = RanActuator(os.environ.get("TGCCS_RAN_XAPP") or cfg["ran"]["xapp"], dry_run=a.dry_run)
        if not RAN.ping():
            sys.exit(f"slice-ctrl xApp not reachable at {RAN.xapp_cmd}")
    out = Path(a.outdir); rawdir = out / "raw"; rawdir.mkdir(parents=True, exist_ok=True)
    (out / "campaign_config.json").write_text(json.dumps(cfg, indent=2))
    w = cfg["workloads"]
    workloads = [dict(zip(w, vals)) for vals in itertools.product(*w.values())]
    cells = [(wl, an, rep) for wl in workloads for an in cfg["actions"] for rep in range(1, cfg["repetitions"] + 1)]
    random.Random(cfg["seed"]).shuffle(cells)
    csv_path = out / "results.csv"
    if csv_path.exists() and csv_path.stat().st_size:
        with csv_path.open() as f:
            old = list(csv.DictReader(f))
            f.seek(0); header = next(csv.reader(f))
        if header != FIELDS:   # migrate to the current column layout instead of appending misaligned rows
            backup = csv_path.with_suffix(f".bak_{time.strftime('%Y%m%d_%H%M%S')}.csv")
            csv_path.rename(backup)
            with csv_path.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore"); w.writeheader()
                for r in old:
                    w.writerow({k: r.get(k, "") for k in FIELDS})
            print(f"migrated results.csv header (backup: {backup.name})", flush=True)
    done = set()
    if csv_path.exists():
        with csv_path.open() as f:
            done = {r["tag"] for r in csv.DictReader(f) if r.get("status") == "ok"}
    todo = [c for c in cells if f"cam{c[0]['camera_mbps']}_s{c[0]['n_sensors']}_p{c[0]['parent_mbps']}_{c[1]}_r{c[2]}" not in done]
    if a.limit:
        todo = todo[: a.limit]
    print(f"cells total={len(cells)} done={len(done)} to_run={len(todo)}", flush=True)
    if a.dry_run:
        for c in todo[:10]:
            print(c)
        return
    writer = None; f = csv_path.open("a", newline="")
    try:
        for idx, (wl, an, rep) in enumerate(todo):
            if idx % cfg["health_every"] == 0:
                p = health()
                if p:
                    print(f"HEALTH FAIL before cell {idx}: {p}; stopping", flush=True)
                    break
            row = None
            for attempt in (1, 2):
                try:
                    row = run_cell(cfg, wl, an, cfg["actions"][an], rep, rawdir)
                    # validity: every service must have delivered something (guards against a cell
                    # interrupted by host sleep or a stalled UE, which would otherwise look like total failure)
                    # a service that delivered packets but failed its requirement is a valid result;
                    # only "no packets at all" (host sleep, stalled UE) makes a cell invalid
                    if int(row["sens_rx"] or 0) == 0 or int(row["ctrl_rx"] or 0) == 0 or int(row["cam_rx"] or 0) == 0:
                        raise RuntimeError(f"invalid cell (a service delivered no packets): "
                                           f"ctrl_rx={row['ctrl_rx']} cam_rx={row['cam_rx']} sens_rx={row['sens_rx']}")
                    row["status"] = "ok"; row["attempt"] = attempt
                    break
                except Exception as e:  # recorded, retried once, never dropped
                    print(f"cell {an} {wl} r{rep} attempt {attempt} failed: {e}", flush=True)
                    hp = health()
                    if hp:
                        print(f"HEALTH FAIL after error: {hp}", flush=True)
                    row = {"tag": f"cam{wl['camera_mbps']}_s{wl['n_sensors']}_p{wl['parent_mbps']}_{an}_r{rep}",
                           "camera_mbps": wl["camera_mbps"], "n_sensors": wl["n_sensors"], "parent_mbps": wl["parent_mbps"],
                           "action": an, "rep": rep, "status": "failed", "attempt": attempt, "gen": str(e)[:300],
                           "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
                    time.sleep(5)
            if writer is None:
                fields = FIELDS
                writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                if csv_path.stat().st_size == 0:
                    writer.writeheader()
            writer.writerow(row); f.flush()
            print(f"[{idx + 1}/{len(todo)}] {row['tag']} {row['status']} cam_late={row.get('cam_late')} aoi={row.get('aoi_mean_ms')} ctrl_miss={row.get('ctrl_miss')}", flush=True)
    finally:
        f.close()
        try:
            restore_baseline(); print("baseline N6 profile restored", flush=True)
        except Exception as e:
            print(f"WARNING: baseline restore failed: {e}", flush=True)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""R4 counterfactual campaign: healthy start, one controlled disturbance per workload (N6 or radio).

  campaign_r4.py <campaign_r4.json> <outdir> [--limit N] [--dry-run] [--only-workloads id,id]

Differences from campaign.py (which is reused unchanged for cell execution and KPIs):
  * workloads are an explicit list with an id and a disturbance label (not a full grid);
  * a base RAN policy (the robot's Configured-Grant-style proactive uplink grant) is part of every cell,
    merged with the action's own RAN policy;
  * per-workload base N6 queues come from the config ("base_queues", relative to the parent rate);
  * optional background uplink flow (bg_ul_mbps) from the sensor UE (mMTC slice): radio contention;
  * raw files and telemetry are stored per workload, rows carry workload_id / disturbance / bg_ul_mbps.
Resumable and fail-safe like campaign.py: cells with status=ok are skipped, a failed cell is retried once
and recorded as failed, health is checked every health_every cells and after failures.
"""
import argparse, csv, json, os, random, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import campaign as C          # noqa: E402  (reuses run_cell, health, set_profile, RAN actuator)

EXTRA = ["workload_id", "disturbance", "bg_ul_mbps", "bg_sent"]
FIELDS = C.FIELDS[:3] + EXTRA + C.FIELDS[3:]


def patched_apply_cell(base_queues):
    """campaign.apply_cell with R4 base queues: q_i = [parent*a + b, parent*c + d] from the config."""
    def apply_cell(wl, action):
        P = int(wl["parent_mbps"] * 1e6)
        q = {}
        for i, (mn, mx) in base_queues.items():
            q[int(i)] = [int(eval_rel(mn, P)), int(eval_rel(mx, P))]
        if "q1_delta" in action:
            q[1] = [q[1][0] + action["q1_delta"][0], q[1][1] + action["q1_delta"][1]]
        if "q3" in action:
            q[3] = list(action["q3"])
        q[1] = [max(1000000, min(q[1][0], P)), max(2000000, min(q[1][1], P))]
        C.set_profile(P, q, action.get("q3_leaf"), priorities={1: 1, 2: 0, 3: 1})
        return q
    return apply_cell


def eval_rel(v, P):
    """number = absolute bit/s; "P-4" style string = relative to the parent rate (Mbit/s offset)."""
    if isinstance(v, (int, float)):
        return v
    v = v.replace(" ", "")
    assert v.startswith("P"), v
    return P + float(v[1:] or 0) * 1e6


def start_bulk(wl, dur):
    mbps = float(wl.get("bg_ul_mbps", 0) or 0)
    if mbps <= 0:
        return None
    s = C.PROFILES["process_sensors"]
    return subprocess.Popen(f"docker exec {s['ue']} python3 /tmp/bulk.py {s['src_ip']} {C.DST} 9 {dur} {mbps}",
                            shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("outdir")
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only-workloads", default="")
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text())
    if C.RanActuator is None:
        sys.exit("tgccs_ran_actuator.py not found")
    C.RAN = C.RanActuator(os.environ.get("TGCCS_RAN_XAPP") or cfg["ran"]["xapp"], dry_run=a.dry_run)
    if not a.dry_run and not C.RAN.ping():
        sys.exit("slice-ctrl xApp not reachable")
    C.apply_cell = patched_apply_cell(cfg["base_queues"])
    base_ran = cfg.get("base_ran", [])
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    (out / "campaign_config.json").write_text(json.dumps(cfg, indent=2))
    wls = cfg["workloads"]
    if a.only_workloads:
        keep = set(a.only_workloads.split(","))
        wls = [w for w in wls if w["id"] in keep]
    cells = [(wl, an, rep) for wl in wls for an in cfg["actions"] for rep in range(1, cfg["repetitions"] + 1)]
    random.Random(cfg["seed"]).shuffle(cells)
    tag = lambda wl, an, rep: f"{wl['id']}_{an}_r{rep}"
    csv_path = out / "results.csv"
    done = set()
    if csv_path.exists():
        with csv_path.open() as f:
            done = {r["tag"] for r in csv.DictReader(f) if r.get("status") == "ok"}
    todo = [c for c in cells if tag(*c) not in done]
    if a.limit:
        todo = todo[: a.limit]
    print(f"cells total={len(cells)} done={len(done)} to_run={len(todo)}", flush=True)
    if a.dry_run:
        for c in todo[:12]:
            print(tag(*c), c[0])
        return
    # helper scripts into the containers (bulk generator; gen/sink are deployed by testbed_ready.sh)
    C.sh(f"docker cp {HERE / 'bulk.py'} {C.PROFILES['process_sensors']['ue']}:/tmp/bulk.py")
    new = not csv_path.exists() or csv_path.stat().st_size == 0
    f = csv_path.open("a", newline="")
    writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
    if new:
        writer.writeheader()
    fails_in_row = 0
    try:
        for idx, (wl, an, rep) in enumerate(todo):
            if idx % cfg["health_every"] == 0:
                p = C.health()
                if p:
                    print(f"HEALTH FAIL before cell {idx}: {p}; stopping", flush=True)
                    break
            action = dict(cfg["actions"][an])
            action["ran"] = base_ran + list(action.get("ran", []))
            wl_c = {k: wl[k] for k in ("camera_mbps", "n_sensors", "parent_mbps")}
            rawdir = out / "w" / wl["id"] / "raw"; rawdir.mkdir(parents=True, exist_ok=True)
            row = None
            for attempt in (1, 2):
                bulk = None
                try:
                    bulk = start_bulk(wl, cfg["duration_s"] + 6)
                    cfg_cell = dict(cfg)
                    if an not in cfg.get("telemetry_actions", list(cfg["actions"])):
                        cfg_cell["telemetry_reps"] = []          # telemetry only where the gate reads it
                    row = C.run_cell(cfg_cell, wl_c, an, action, rep, rawdir)
                    bg = ""
                    if bulk is not None:
                        bg = bulk.communicate(timeout=60)[0].strip()
                        if bulk.returncode != 0:
                            raise RuntimeError(f"bulk generator failed: {bg}")
                    if int(row["sens_rx"] or 0) == 0 or int(row["ctrl_rx"] or 0) == 0 or int(row["cam_rx"] or 0) == 0:
                        raise RuntimeError(f"invalid cell (a service delivered no packets): ctrl_rx={row['ctrl_rx']} "
                                           f"cam_rx={row['cam_rx']} sens_rx={row['sens_rx']}")
                    row.update(status="ok", attempt=attempt, tag=tag(wl, an, rep), workload_id=wl["id"],
                               disturbance=wl["disturbance"], bg_ul_mbps=wl.get("bg_ul_mbps", 0), bg_sent=bg)
                    break
                except Exception as e:
                    if bulk is not None and bulk.poll() is None:
                        bulk.kill()
                    print(f"cell {tag(wl, an, rep)} attempt {attempt} failed: {e}", flush=True)
                    hp = C.health()
                    if hp:
                        print(f"HEALTH FAIL after error: {hp}", flush=True)
                    row = {"tag": tag(wl, an, rep), "workload_id": wl["id"], "disturbance": wl["disturbance"],
                           "bg_ul_mbps": wl.get("bg_ul_mbps", 0), "camera_mbps": wl["camera_mbps"],
                           "n_sensors": wl["n_sensors"], "parent_mbps": wl["parent_mbps"], "action": an, "rep": rep,
                           "status": "failed", "attempt": attempt, "gen": str(e)[:300],
                           "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
                    time.sleep(5)
            writer.writerow(row); f.flush()
            fails_in_row = fails_in_row + 1 if row["status"] != "ok" else 0
            print(f"[{idx + 1}/{len(todo)}] {row['tag']} {row['status']} ctrl={row.get('ctrl_miss')} "
                  f"cam={row.get('cam_late')} sens={row.get('fresh_viol')}", flush=True)
            if fails_in_row >= 3:
                print("3 failed cells in a row; stopping for a RAN restart", flush=True)
                sys.exit(3)
    finally:
        f.close()
        try:
            C.restore_baseline(); print("baseline N6 profile restored", flush=True)
        except Exception as e:
            print(f"WARNING: baseline restore failed: {e}", flush=True)


if __name__ == "__main__":
    main()

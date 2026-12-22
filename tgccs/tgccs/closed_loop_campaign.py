#!/usr/bin/env python3
"""Closed-loop campaign (paper Sec. 6.7): every scenario x policy x repetition, with a RAN-control health
check before each run, a full RAN-control restart after a failure, and resume (runs with a result file are
skipped). Policies are (label, controller policy, frozen model):

  PROFILES_JSON=.../profiles_ran_slices.json python -m tgccs.closed_loop_campaign --reps 5 --out results_closed_loop_r3

Policies and the looser TG-CCS operating point were fixed on 2026-12-14 before any closed-loop run.
"""
import argparse, json, subprocess, time, traceback
from pathlib import Path

from .config import ROOT, HARNESS
from .actions import enable_ran_actions
from .freeze import load_frozen
from . import scenario as S

RAN = HARNESS.parent / "ran"
XAPP = "192.168.71.171:7000"
SCENARIOS = ["ran_contention", "sensor_burst", "camera_increase"]
from .actions import R4_MODE
if R4_MODE:   # R4 closed loop (fixed 2026-12-22 before any R4 result): healthy start, one disturbance at t = 20 s
    SCENARIOS = ["r4_n6_drop", "r4_sensor_burst", "r4_camera_surge_n6", "r4_radio_surge"]
POLICIES = [("none", "none", "config/frozen_model_r3_ran.json"),
            ("rule", "rule", "config/frozen_model_r3_ran.json"),
            ("model", "model", "config/frozen_model_r3_ran.json"),
            ("tgccs", "tgccs", "config/frozen_model_r3_ran.json"),
            ("tgccs_e04a02", "tgccs", "config/frozen_model_r3_ran_e04_a02.json")]
if R4_MODE:
    POLICIES = [("none", "none", "config/frozen_model_r4.json"), ("rule", "rule", "config/frozen_model_r4.json"),
                ("model", "model", "config/frozen_model_r4.json"), ("tgccs", "tgccs", "config/frozen_model_r4.json"),
                ("tgccs_e04a02", "tgccs", "config/frozen_model_r4_e04_a02.json"),
                ("per_action", "per_action", "config/frozen_model_r4.json")]   # R5 pre-registration, sec. 5


def sh(cmd, timeout=600):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).strip()


def healthy():
    rc, _ = sh(f"python3 -I {RAN}/ran_ctl.py --xapp {XAPP} health", 60)
    if rc:
        return False, "xApp health failed"
    rc, out = sh(f"python3 -I {RAN}/ran_ctl.py --xapp {XAPP} get", 60)
    try:
        d = json.loads(out)
    except Exception:
        return False, "slice report unreadable"
    base = [{"id": 2, "label": "rrm:0,100,0,2,112233,10,10"}] if R4_MODE else []   # R4: the robot's base grant only
    if d["dl"] or [s for s in d["ul"] if s not in base]:
        return False, f"leftover RAN slices ul={d['ul']} dl={d['dl']}"
    return True, "ok"


def repair(log):
    log(f"full RAN-control restart")
    ues = "oai-nr-ue oai-nr-ue2 oai-nr-ue7" if R4_MODE else "oai-nr-ue oai-nr-ue2 oai-nr-ue3 oai-nr-ue7"   # R4: 3 UEs
    sh(f'RAN_UES="{ues}" {RAN}/restart_ran_control.sh', 600)
    rc, out = sh(f"{HARNESS}/testbed_ready.sh --repair", 600)
    log(f"testbed_ready: {out.splitlines()[-1] if out else rc}")
    # the UEs are recreated: re-read their addresses for the generators
    S.PROF.clear(); S.PROF.update(S.TE.load_profiles()["services"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--out", default=str(ROOT / "results_closed_loop_r3")); ap.add_argument("--max-repairs", type=int, default=8)
    a = ap.parse_args()
    enable_ran_actions()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    logf = open(out / "campaign.log", "a")

    def log(msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        print(line, flush=True); logf.write(line + "\n"); logf.flush()

    models = {m: load_frozen(ROOT / m) for _, _, m in POLICIES}
    jobs = [(sc, rep, pol) for rep in range(1, a.reps + 1) for sc in SCENARIOS for pol in POLICIES]
    repairs = 0
    log(f"start: {len(jobs)} runs")
    for k, (scn, rep, (label, policy, model)) in enumerate(jobs, 1):
        tag = f"{scn}_{label}_r{rep}"
        if (out / f"{tag}_result.json").exists():
            continue
        sc = json.loads((ROOT / "scenarios" / f"{scn}.json").read_text())
        for attempt in (1, 2):
            ok, why = healthy()
            if not ok:
                log(f"[{k}/{len(jobs)}] {tag}: unhealthy before run ({why})")
                if repairs >= a.max_repairs:
                    log("too many repairs, stopping"); return 1
                repairs += 1; repair(log)
                ok, why = healthy()
                if not ok:
                    log(f"still unhealthy after repair ({why}), stopping"); return 1
            frozen, pred = models[model]
            try:
                r = S.run_once(sc, policy, frozen, pred, out, tag, ran={"xapp": XAPP, "kpm": True})
            except Exception as e:
                log(f"[{k}/{len(jobs)}] {tag} attempt {attempt} error: {e!r}"[:400])
                (out / f"{tag}_result.json").unlink(missing_ok=True)
                continue
            ok, why = healthy()
            if not ok:                                   # the run itself may have been disturbed: discard it
                log(f"[{k}/{len(jobs)}] {tag} attempt {attempt}: unhealthy after run ({why}); discarded")
                (out / f"{tag}_result.json").rename(out / f"{tag}_result.discarded.json")
                continue
            o = r["overall"]
            log(f"[{k}/{len(jobs)}] {tag} ok control_miss={o['control_miss']:.3f} camera_late={o['camera_late']:.3f} "
                f"sensors_viol={o['sensors_viol']:.3f} actions={[x['action'] for x in r['actions']]}")
            break
    log("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

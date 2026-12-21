#!/usr/bin/env python3
"""Operator CLI for RAN control (wraps tgccs/tgccs_ran_actuator.py; xApp address from ue_slices.yaml).

  ran_ctl.py ping | get | clear
  ran_ctl.py apply '[[2,"ul",0,100,0,10,10],[1,"ul",0,40,0]]'      TG-CCS action format (sst, dir, min, max, ded[, per, prb])
  ran_ctl.py quota <slice|sst> <min> <max> [ded] [dl|ul|both]        e.g. quota embb 0 40 0 ul
  ran_ctl.py grant <slice|sst> <period_slots> [prb]                   e.g. grant urllc 10 10
  ran_ctl.py ues                                                      UE -> slice as resolved by the gNB
  ran_ctl.py health                                                   exit 0 if xApp answers and gNB slice reports are fresh
Slice names (embb/urllc/mmtc) map to SST via ue_slices.yaml. --xapp HOST:PORT overrides the address.
"""
import argparse, json, sys
from pathlib import Path
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tgccs"))
from tgccs_ran_actuator import RanActuator, RanError  # noqa: E402

CFG = yaml.safe_load((HERE / "ue_slices.yaml").read_text())


def sst_of(x):
    return int(x) if str(x).isdigit() else int(CFG["slices"][x]["sst"])


def health(r, max_age_s=2.0):
    """xApp reachable and the gNB's slice indications fresh (the E2 path from the gNB through the RIC works).
    Stale reports = the RIC/agent path is stuck -> restart_ran_control.sh."""
    import time
    if not r.ping():
        return False, f"FAIL: slice-ctrl xApp not reachable at {r.xapp_cmd}"
    s1 = r.state().get("tstamp_us", 0)
    time.sleep(0.5)
    s2 = r.state().get("tstamp_us", 0)
    age = time.time() - s2 / 1e6
    if s2 <= s1 or age > max_age_s:
        return False, f"FAIL: gNB slice reports stale (last {age:.1f} s ago) - E2 path stuck; run restart_ran_control.sh"
    return True, f"OK: xApp reachable, gNB slice reports fresh ({age * 1000:.0f} ms), {len(r.state().get('ues', []))} UEs"


def main():
    rc = CFG["ran_control"]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xapp", default=f"{rc['xapp_ip']}:{rc['xapp_port']}")
    ap.add_argument("cmd", choices=["ping", "get", "clear", "apply", "quota", "grant", "ues", "health"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    r = RanActuator(a.xapp)
    v = a.args
    if a.cmd == "ping":
        ok = r.ping(); print("pong" if ok else f"no reply from {a.xapp}"); sys.exit(0 if ok else 1)
    if a.cmd == "health":
        ok, msg = health(r); print(msg); sys.exit(0 if ok else 1)
    if a.cmd == "get":
        print(json.dumps(r.state(), indent=1))
    elif a.cmd == "ues":
        for rnti, (dl, ul) in r.ue_slices().items():
            print(f"rnti {rnti}: dl slice {dl}  ul slice {ul}")
    elif a.cmd == "clear":
        print(f"cleared in {r.clear():.3f} s")
    elif a.cmd == "apply":
        print(f"applied in {r.apply(json.loads(v[0])):.3f} s")
    elif a.cmd == "quota":
        dt = r.set_quota(sst_of(v[0]), int(v[1]), int(v[2]), int(v[3]) if len(v) > 3 else 0, v[4] if len(v) > 4 else "both")
        print(f"set in {dt:.3f} s")
    elif a.cmd == "grant":
        print(f"set in {r.set_ul_grant(sst_of(v[0]), int(v[1]), int(v[2]) if len(v) > 2 else 0):.3f} s")


if __name__ == "__main__":
    try:
        main()
    except (RanError, ValueError, KeyError, IndexError) as e:
        print(f"error: {e}", file=sys.stderr); sys.exit(2)

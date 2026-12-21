#!/usr/bin/env python3
"""Closed-loop campaign analysis (paper Sec. 7, closed loop).

  python -m tgccs.closed_loop_analysis results_closed_loop_r3 --out results_closed_loop_r3.md

Per scenario and policy, over the repetitions: KPIs over the whole run and after the load event, robot
breaches per minute, number of actuations (re-decisions that changed the configuration), and actuation
latency per domain over all runs.
"""
import argparse, json, statistics as st
from collections import defaultdict
from pathlib import Path

ORDER = ["none", "rule", "model", "tgccs", "tgccs_e04a02"]
NAMES = {"none": "no action", "rule": "intuitive rule", "model": "model only", "tgccs": "TG-CCS (eps 0.3, alpha 0.1)",
         "tgccs_e04a02": "TG-CCS (eps 0.4, alpha 0.2)"}
K = ["control_miss", "camera_late", "sensors_viol"]


def fmt(v):
    return f"{st.mean(v):.3f} [{min(v):.3f}, {max(v):.3f}]" if v else "-"


def load(d):
    runs = []
    for f in sorted(Path(d).glob("*_result.json")):
        if f.name.endswith(".discarded.json"):
            continue
        r = json.loads(f.read_text())
        sc = r["scenario"]
        r["label"] = r["tag"][len(sc) + 1: r["tag"].rfind("_r")]
        runs.append(r)
    return runs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--out"); a = ap.parse_args()
    runs = load(a.dir)
    g = defaultdict(list)
    for r in runs:
        g[(r["scenario"], r["label"])].append(r)
    L = ["# Closed-loop campaign (R3-RAN testbed, live controller)\n",
         f"{len(runs)} valid runs. Values: mean [min, max] over repetitions. 'after event' = from 2 s after the load "
         "event to the end of the run (per-second KPI series). Actuations = configuration changes applied.\n"]
    for sc in sorted({s for s, _ in g}):
        ev = g[(sc, next(l for s, l in g if s == sc))][0]["events"]
        t_ev = ev[0]["t"] if ev else 0
        L += [f"\n## {sc} (event: {ev[0] if ev else '-'})\n",
              "| policy | n | robot miss | robot breaches/min | camera late | sensor viol. | robot miss after event | camera late after event | sensor viol. after event | actuations | actions applied |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for lab in ORDER:
            rs = g.get((sc, lab))
            if not rs:
                continue
            ov = {k: [r["overall"][k] for r in rs] for k in K}
            dur = max(s["t"] for s in rs[0]["series"]) + 1 - 3
            br = [r["overall"]["control_breaches"] * 60.0 / dur for r in rs]
            aft = {k: [st.mean(s[k] for s in r["series"] if s["t"] >= t_ev + 2 and s[k] is not None) for r in rs] for k in K}
            nact = [len(r["actions"]) for r in rs]
            acts = defaultdict(int)
            for r in rs:
                for x in r["actions"]:
                    acts[x["action"]] += 1
            top = ", ".join(f"{k} x{v}" for k, v in sorted(acts.items(), key=lambda kv: -kv[1])[:3]) or "-"
            L.append(f"| {NAMES[lab]} | {len(rs)} | {fmt(ov['control_miss'])} | {st.mean(br):.1f} | {fmt(ov['camera_late'])} | {fmt(ov['sensors_viol'])} | "
                     f"{fmt(aft['control_miss'])} | {fmt(aft['camera_late'])} | {fmt(aft['sensors_viol'])} | {st.mean(nact):.1f} [{min(nact)}, {max(nact)}] | {top} |")
    lat = defaultdict(list)
    for r in runs:
        for x in r["actions"]:
            for k, v in (x.get("latency") or {}).items():
                if v:
                    lat[k].append(v * 1000)
    L += ["\n## Actuation latency per domain (all runs, ms)\n", "| domain | n | median | p95 | max |", "|---|---|---|---|---|"]
    for k, v in sorted(lat.items()):
        v = sorted(v)
        L.append(f"| {k.replace('_s', '')} | {len(v)} | {st.median(v):.0f} | {v[int(.95 * (len(v) - 1))]:.0f} | {v[-1]:.0f} |")
    text = "\n".join(L)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()

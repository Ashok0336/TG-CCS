#!/usr/bin/env python3
"""Run-to-run variability of the collateral change vs its workload mean (explains TG-CCS's conservativeness).

  python -m tgccs.window_noise <results.csv> [--action A] [--camera 10] [--out window_noise.md]

For the action TG-CCS selects on R3-RAN (robot grant + small reallocation + head-drop) and the workloads where the
camera can still degrade, compares the per-run camera change (the event Theorem 1 bounds) with the change of the
mean over repetitions. A same-run guarantee must cover the per-run spread, however accurate the model is.
"""
import argparse, statistics as st
from collections import defaultdict
from .data import load_rows, build_units
from .actions import enable_ran_actions


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("csv", nargs="+")
    ap.add_argument("--action", default="ran_ctrl_grant_realloc_s_small_headdrop_20")
    ap.add_argument("--camera", type=float, default=10.0); ap.add_argument("--out")
    a = ap.parse_args()
    enable_ran_actions()
    units = build_units(load_rows(a.csv))
    by = defaultdict(list)
    for (w, _), u in units.items():
        if a.action in u and "none" in u and w.camera_mbps == a.camera:
            by[w].append(u)
    L = [f"# Window-level variability of the camera change under {a.action} (camera {a.camera:g} Mbit/s)\n",
         "| workload | mean change (over reps) | per-run changes | sd of camera late ratio under no action |", "|---|---|---|---|"]
    runs, means = [], []
    for w in sorted(by, key=lambda w: w.label()):
        us = by[w]
        d = [u[a.action].y["camera"] - u["none"].y["camera"] for u in us]
        m = st.mean(u[a.action].y["camera"] for u in us) - st.mean(u["none"].y["camera"] for u in us)
        runs += d; means.append(m)
        L.append(f"| {w.label()} | {m:+.3f} | {' '.join(f'{x:+.2f}' for x in d)} | {st.pstdev([u['none'].y['camera'] for u in us]):.3f} |")
    s = sorted(runs)
    L.append(f"\nper-run change: min {min(runs):+.3f}, 90th percentile {s[int(0.9 * len(s))]:+.3f}, max {max(runs):+.3f} ({len(runs)} runs); "
             f"workload-mean change: max {max(means):+.3f} ({len(means)} workloads)")
    text = "\n".join(L); print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()

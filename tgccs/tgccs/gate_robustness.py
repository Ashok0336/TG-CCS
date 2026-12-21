#!/usr/bin/env python3
"""Robustness of the telemetry gate to clock errors between capture points (paper Sec. 7, threats to validity).

  python -m tgccs.gate_robustness <telemetry_dir> [more dirs] [--offsets 0.1,0.5,1,2,5,10] [--trials 200] [--out f.md]

In the prototype all capture points share one host clock, so segment delays are exact. A distributed deployment
synchronizes the capture points (PTP) or uses 3GPP QoS monitoring, leaving a residual offset between clocks.
Zero-mean per-packet timestamp jitter does not bias the windowed MEAN segment delays the gate uses; a constant
offset does. Model: the clocks of the N3, N6 and edge capture points are offset from the UE clock by independent
delta_k ~ U[-d, d]. A measured segment delay then becomes
  RAN' = RAN + delta_N3,  UPF' = UPF - delta_N3 + delta_N6,  N6' = N6 - delta_N6 + delta_E
(negative values are clipped at 0). For every (run, service) segment summary, the gate class (N6 if the N6
share >= gamma, otherwise the dominant segment) is recomputed under random offsets and compared with the class
under exact clocks. Reported per offset bound d: agreement rate overall and per service, and the fraction of
records whose class flips between RAN and N6 (the flip that would select actions in the wrong domain).
"""
import argparse, json, random, statistics as st
from pathlib import Path

from .config import Params

SVC = {"motion_control": "control", "camera_inspection": "camera", "process_sensors": "sensors"}


def gate_class(seg, gamma):
    tot = sum(seg.values())
    if tot <= 0:
        return None
    share = {k: v / tot for k, v in seg.items()}
    if share["N6"] >= gamma:
        return "N6"
    return max(("RAN", "UPF", "N6"), key=lambda k: share[k])


def perturb(seg, dN3, dN6, dE):
    return {"RAN": max(0.0, seg["RAN"] + dN3), "UPF": max(0.0, seg["UPF"] - dN3 + dN6),
            "N6": max(0.0, seg["N6"] - dN6 + dE)}


def load_records(dirs):
    recs = []
    for d in dirs:
        for f in sorted(Path(d).glob("*_segments.json")):
            data = json.loads(f.read_text())
            for long, short in SVC.items():
                s = data.get(long, {}).get("segments_ms")
                if s and all(k in s and s[k].get("mean") is not None for k in ("RAN", "UPF", "N6")):
                    recs.append((f.name, short, {k: float(s[k]["mean"]) for k in ("RAN", "UPF", "N6")}))
    return recs


def evaluate(recs, offsets_ms, gamma, trials=200, seed=1):
    rnd = random.Random(seed)
    base = [(n, svc, seg, gate_class(seg, gamma)) for n, svc, seg in recs]
    base = [r for r in base if r[3] is not None]
    rows = []
    for d in offsets_ms:
        agree = {"all": [], "control": [], "camera": [], "sensors": []}
        flip = []
        for _, svc, seg, c0 in base:
            for _ in range(trials):
                c = gate_class(perturb(seg, rnd.uniform(-d, d), rnd.uniform(-d, d), rnd.uniform(-d, d)), gamma)
                ok = c == c0
                agree["all"].append(ok); agree[svc].append(ok)
                flip.append({c, c0} == {"RAN", "N6"})
        rows.append({"offset_ms": d, **{k: st.mean(v) if v else float("nan") for k, v in agree.items()},
                     "ran_n6_flip": st.mean(flip)})
    classes = {}
    for _, svc, _, c0 in base:
        classes.setdefault(svc, {}).setdefault(c0, 0)
        classes[svc][c0] += 1
    return rows, classes, len(base)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="+"); ap.add_argument("--offsets", default="0.1,0.5,1,2,5,10")
    ap.add_argument("--trials", type=int, default=200); ap.add_argument("--out")
    a = ap.parse_args()
    gamma = Params().gamma
    rows, classes, n = evaluate(load_records(a.dirs), [float(x) for x in a.offsets.split(",")], gamma, a.trials)
    L = [f"# Telemetry-gate robustness to capture-point clock offsets (gamma={gamma})\n",
         f"{n} (run, service) segment summaries; gate class under exact clocks: {classes}  ",
         f"offsets of the N3, N6 and edge capture clocks ~ U[-d, d] relative to the UE clock, {a.trials} draws per record\n",
         "| offset bound d (ms) | agreement (all) | control | camera | sensors | RAN<->N6 flips |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['offset_ms']:g} | {r['all']:.3f} | {r['control']:.3f} | {r['camera']:.3f} | {r['sensors']:.3f} | {r['ran_n6_flip']:.3f} |")
    text = "\n".join(L)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Merge telemetry taps into per-packet segment delays (Section III-B of the paper).

  segments.py <ue.jsonl> <n3.jsonl> <n6.jsonl> <edge.jsonl> [--out summary.json] [--window W]

Points: UE (tunnel egress) -> N3 (UPF ingress, GTP-U) -> N6 (UPF egress) -> E (edge ingress).
Segments: RAN = N3 - UE, UPF = N6 - N3, N6 = E - N6.
Packets are matched by (kind, k1, k2). Packets missing at a point are counted, not guessed.
Output per service: matched packets, mean/p50/p95 of each segment, segment shares sigma, and
the share time series per window W (for the telemetry gate).
"""
import argparse, json, statistics as st
from collections import defaultdict

KIND = {1: "motion_control", 2: "camera_inspection", 3: "process_sensors"}
POINTS = ("UE", "N3", "N6", "E")

def load(path):
    rows = {}
    with open(path) as f:
        header = json.loads(f.readline())
        for line in f:
            ts, kind, k1, k2 = json.loads(line)
            key = (kind, k1, k2)
            if key not in rows:          # first sighting at this point
                rows[key] = ts
    return header, rows

def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None

def merge(taps, window=1.0):
    keys = set().union(*[set(t) for t in taps.values()])
    per = defaultdict(lambda: defaultdict(list)); series = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    missing = defaultdict(lambda: defaultdict(int)); negative = 0
    t0 = min(min(t.values()) for t in taps.values() if t)
    for key in keys:
        ts = [taps[p].get(key) for p in POINTS]
        svc = KIND.get(key[0], "other")
        for p, v in zip(POINTS, ts):
            if v is None:
                missing[svc][p] += 1
        if any(v is None for v in ts):
            continue
        seg = {"RAN": ts[1] - ts[0], "UPF": ts[2] - ts[1], "N6": ts[3] - ts[2]}
        if min(seg.values()) < -1e-4:
            negative += 1
            continue
        w = int((ts[0] - t0) // window)
        for s, d in seg.items():
            per[svc][s].append(d * 1000)
            series[svc][w][s].append(d * 1000)
        per[svc]["E2E"].append((ts[3] - ts[0]) * 1000)
    out = {"negative_dropped": negative}
    for svc, segs in per.items():
        e2e = st.mean(segs["E2E"])
        out[svc] = {
            "matched": len(segs["E2E"]),
            "missing_at": dict(missing[svc]),
            "e2e_ms": {"mean": round(e2e, 3), "p50": round(pct(segs["E2E"], .5), 3), "p95": round(pct(segs["E2E"], .95), 3)},
            "segments_ms": {s: {"mean": round(st.mean(v), 3), "p50": round(pct(v, .5), 3), "p95": round(pct(v, .95), 3)}
                            for s, v in segs.items() if s != "E2E"},
            "share": {s: round(st.mean(segs[s]) / e2e, 4) if e2e > 0 else None for s in ("RAN", "UPF", "N6")},
            "share_series": [{"w": w, **{s: round(st.mean(d[s]) / max(1e-9, sum(st.mean(d[x]) for x in ("RAN", "UPF", "N6"))), 4)
                                         for s in ("RAN", "UPF", "N6")}} for w, d in sorted(series[svc].items())],
        }
    return out

def main():
    ap = argparse.ArgumentParser()
    for p in POINTS:
        ap.add_argument(p.lower())
    ap.add_argument("--out"); ap.add_argument("--window", type=float, default=1.0)
    a = ap.parse_args()
    taps = {p: load(getattr(a, p.lower()))[1] for p in POINTS}
    res = merge(taps, a.window)
    txt = json.dumps(res, indent=1)
    if a.out:
        open(a.out, "w").write(txt)
    for svc, r in res.items():
        if isinstance(r, dict) and "segments_ms" in r:
            print(f"{svc:18s} matched={r['matched']:6d} e2e_mean={r['e2e_ms']['mean']:8.2f} ms  share RAN/UPF/N6 = "
                  f"{r['share']['RAN']}/{r['share']['UPF']}/{r['share']['N6']}  missing={r['missing_at']}")
    print("negative-delay packets dropped:", res["negative_dropped"])

if __name__ == "__main__":
    main()

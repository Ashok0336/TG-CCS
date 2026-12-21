#!/usr/bin/env python3
"""Summarize n6_probe.py receiver outputs: bulk rx rate and per-probe latency/loss in the steady window."""
import json, sys
from pathlib import Path

def pct(xs, q):
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else float("nan")

out = Path(sys.argv[1]); phases = sys.argv[2].split(",")
lo, hi = 3, 13
for ph in phases:
    p = out / f"{ph}.json"
    if not p.exists():
        print(f"{ph}: missing"); continue
    d = json.loads(p.read_text())
    b = [v * 8 / 1e6 for k, v in d["bulk_bytes_per_sec"].items() if lo <= int(k) <= hi]
    line = f"{ph:9s} bulk_rx={sum(b) / len(b) if b else 0:6.2f} Mbit/s"
    for port, rows in sorted(d["probes"].items()):
        w = [r for r in rows if lo <= r[0] <= hi]
        lat = sorted(r[2] for r in w)
        expected = (hi - lo) * 100
        line += f" | {port}: rx={len(w)}/{expected} p50={pct(lat, .5):7.2f} p95={pct(lat, .95):7.2f} p99={pct(lat, .99):7.2f} ms"
    print(line)

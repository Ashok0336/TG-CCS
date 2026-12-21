#!/usr/bin/env python3
import json, re, statistics, sys
from pathlib import Path

out = Path(sys.argv[1])
print("datapath:", (out / "datapath.txt").read_text().strip())
for phase in ("correct", "wrong", "correct2"):
    p = out / f"{phase}.json"
    if not p.exists():
        print(phase, "missing"); continue
    d = json.loads(p.read_text())
    bb = {int(k): v for k, v in d["bulk_bytes_per_sec"].items()}
    steady = [bb[s] * 8 / 1e6 for s in sorted(bb) if 2 <= s <= 13]
    delays = sorted(x[1] for x in d["ctrl_delays"] if 2 <= x[0] <= 13)
    def pct(q):
        return delays[min(len(delays) - 1, int(q * len(delays)))] if delays else float("nan")
    print(f"{phase:9s} bulk_rx_mbps={statistics.mean(steady) if steady else 0:6.2f} "
          f"ctrl_rx={d['ctrl_received']:4d} ctrl_p50={pct(.5):8.2f}ms p95={pct(.95):8.2f}ms p99={pct(.99):8.2f}ms")
txt = (out / "counters.txt").read_text()
for block in txt.split("## ")[1:]:
    name = block.splitlines()[0]
    if not name.startswith("after"):
        continue
    qs = re.findall(r"queue (\d+): bytes=(\d+)", block)
    flows = re.findall(r"n_bytes=(\d+).*tp_dst=(\d+)", block)
    print(f"{name:15s} queue_bytes={dict(qs)} flow_bytes={ {p: b for b, p in flows} }")

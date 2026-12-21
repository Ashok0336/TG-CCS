#!/usr/bin/env python3
"""Fig. (RQ7): actuation latency per control domain in the closed-loop campaign (every applied reconfiguration
of the 75 runs) and TG-CCS decision time. Data: tgccs/results_closed_loop_r3/*_result.json (measured),
tgccs/results_decision_time_r3_ran.md. Outputs ../fig_latency.pdf/.png"""
import json, re, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text

HERE = Path(__file__).resolve().parent
T = HERE.parents[2] / "tgccs"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 7.8, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.2, "xtick.labelsize": 6.8, "ytick.labelsize": 7.0,
                     "pdf.fonttype": 42})
import sys
sys.path.insert(0, str(T))
from tgccs.actions import CATALOGUE, enable_ran_actions
enable_ran_actions()


def changed(prev, new):
    """Domains whose configuration actually changes between two actions (no-op calls are not actuations)."""
    a, b = CATALOGUE[prev], CATALOGUE[new]
    return {"ran_s": a.ran != b.ran, "n6_s": (a.q3, a.q1_delta, a.q3_leaf) != (b.q3, b.q1_delta, b.q3_leaf),
            "app_s": a.cam_rate_factor != b.cam_rate_factor}


lat = {"ran_s": [], "app_s": [], "n6_s": []}
for f in sorted((T / "results_closed_loop_r3").glob("*_result.json")):
    prev = "none"
    for x in json.loads(f.read_text())["actions"]:
        ch = changed(prev, x["action"])
        for k, v in (x.get("latency") or {}).items():
            if v and k in lat and (ch[k] or k == "app_s"):   # app: command is sent with every reconfiguration
                lat[k].append(v * 1000)
        prev = x["action"]
dt = re.search(r"median=([\d.]+) ms p95=([\d.]+)", (T / "results_decision_time_r3_ran.md").read_text())
D = [("decision (TG-CCS, 19 actions)", None, "#5b9bd5"), ("RAN policy via E2 xApp*", "ran_s", "#ee9a5f"),
     ("N6 queues via ONOS / OVSDB", "n6_s", "#9a8ee0"), ("camera-rate command**", "app_s", "#5fb98e")]
fig, ax = plt.subplots(figsize=(7.16, 1.9))
for k, (lab, key, c) in enumerate(D):
    if key is None:
        med, p95 = float(dt.group(1)), float(dt.group(2))
        ax.scatter([med], [k], s=30, color=c, zorder=3); ax.plot([med, p95], [k, k], color=c, lw=1.4)
        ax.text(p95 * 1.4, k, f"median {med:.2f} ms, p95 {p95:.2f} ms", va="center", fontsize=6.5)
        continue
    v = sorted(lat[key])
    ax.scatter(v, [k + ((i % 7) - 3) * 0.05 for i in range(len(v))], s=6, color=c, alpha=0.5, lw=0)
    med, p95 = st.median(v), v[int(0.95 * (len(v) - 1))]
    ax.plot([med, med], [k - 0.3, k + 0.3], color="#3a3a3a", lw=1.4)
    ax.text(max(v) * 1.15, k, f"median {med:.0f} ms, p95 {p95:.0f} ms (n={len(v)})", va="center", fontsize=6.5)
ax.set_xscale("log"); ax.set_xlim(0.1, 2e4)
ax.set_yticks(range(len(D))); ax.set_yticklabels([l for l, _, _ in D]); ax.invert_yaxis()
ax.set_xlabel("time [ms] (log)")
ax.grid(axis="x", color="#d9d9d9", lw=0.5); ax.set_axisbelow(True)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
# footnotes (* polling resolution, ** rate never changed) are in the LaTeX caption
fig.savefig(HERE.parent / "fig_latency.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_latency.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_latency", {k: len(v) for k, v in lat.items()})

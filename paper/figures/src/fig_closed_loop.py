#!/usr/bin/env python3
"""Fig.: closed-loop runs on the testbed (live controller, R4 configuration). Rows: scenarios; columns: camera
late-frame ratio and sensor freshness violations per second (the robot missed no deadline in any run); line = mean
over 3 repetitions, band = min-max; dotted vertical line = disturbance at t = 20 s.
Data: tgccs/results_closed_loop_r4/*_result.json (measured).
Outputs ../fig_closed_loop.pdf/.png"""
import json, statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text

HERE = Path(__file__).resolve().parent
DIR = HERE.parents[2] / "tgccs/results_closed_loop_r4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 7.8, "axes.titleweight": "bold",
                     "axes.labelsize": 7.2, "xtick.labelsize": 6.6, "ytick.labelsize": 6.6, "pdf.fonttype": 42})
INK, GRID = "#3a3a3a", "#d9d9d9"
POL = [("none", "no action", "#a6a6a6", "-"), ("rule", "intuitive rule (N6)", "#d9706a", "-"),
       ("model", "model only", "#e5a54b", "-"), ("per_action", "per-action conformal", "#5aa469", "-"),
       ("tgccs", r"TG-CCS", "#4f86c6", (0, (2.5, 1.5)))]
SC = [("r4_n6_drop", "N6 capacity drop\n(24 → 14 Mbit/s)"), ("r4_sensor_burst", "sensor burst\n(25 → 75 sensors)"),
      ("r4_camera_surge_n6", "camera surge, N6\n(10 → 19 Mbit/s)"), ("r4_radio_surge", "camera surge, radio\n(20 → 32 Mbit/s)")]
KP = [("camera_late", "camera late frames"), ("sensors_viol", "sensor freshness violations")]

runs = defaultdict(list)
for f in sorted(DIR.glob("*_result.json")):
    r = json.loads(f.read_text())
    lab = r["tag"][len(r["scenario"]) + 1: r["tag"].rfind("_r")]
    runs[(r["scenario"], lab)].append(r)

fig, axs = plt.subplots(len(SC), len(KP), figsize=(7.16, 5.6), sharex=True, sharey=True,
                        gridspec_kw={"hspace": 0.32, "wspace": 0.08})
for i, (sc, sc_lab) in enumerate(SC):
    for j, (k, k_lab) in enumerate(KP):
        ax = axs[i, j]
        for lab, name, col, ls in POL:
            rs = runs.get((sc, lab))
            if not rs:
                continue
            ts = sorted({s["t"] for s in rs[0]["series"]})
            per_t = [[next(s[k] for s in r["series"] if s["t"] == t) for r in rs] for t in ts]
            per_t = [[v for v in vals if v is not None] for vals in per_t]
            m = [st.mean(v) if v else float("nan") for v in per_t]
            ax.fill_between(ts, [min(v) if v else float("nan") for v in per_t], [max(v) if v else float("nan") for v in per_t],
                            color=col, alpha=0.10, lw=0)
            ax.plot(ts, m, color=col, ls=ls, lw=1.3, label=f"{name} (n={len(rs)})" if (i, j) == (0, 0) else name)
            ev = rs[0]["events"]
        if ev:
            ax.axvline(ev[0]["t"], color=INK, lw=0.8, ls=":")
        ax.set_ylim(-0.03, 1.05)
        ax.grid(axis="y", color=GRID, lw=0.5); ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        if i == 0:
            ax.set_title(k_lab, loc="center")
        if j == 0:
            ax.set_ylabel(sc_lab)
        if i == len(SC) - 1:
            ax.set_xlabel("time [s]")
h, l = [], []
for ax in axs.flat:
    for hh, ll in zip(*ax.get_legend_handles_labels()):
        if ll.split(" (n=")[0] not in [x.split(" (n=")[0] for x in l]:
            h.append(hh); l.append(ll)
fig.legend(h, [x.split(" (n=")[0] for x in l], ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.0), frameon=False,
           fontsize=6.7, handlelength=2.2, columnspacing=1.0)
fig.savefig(HERE.parent / "fig_closed_loop.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_closed_loop.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_closed_loop;", {f"{s}/{l}": len(v) for (s, l), v in sorted(runs.items())})

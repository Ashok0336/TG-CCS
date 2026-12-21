#!/usr/bin/env python3
"""Fig. (RQ1): change of each service's violation ratio under each corrective action relative to inaction, per
workload (R3-RAN, means over 5 repetitions). Diverging scale: blue = improved, grey = unchanged, red = worse.
Cells with a camera degradation > 0.10 (chance level 1.2 of 18 workloads) are marked with a dot.
Data: results_r3_ran_2026-12-13/results.csv (measured). Outputs ../fig_harm.pdf/.png"""
import csv, statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
CSV = HERE.parents[2] / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_2026-12-13/results.csv"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 8.0, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "xtick.labelsize": 5.6, "ytick.labelsize": 6.8, "pdf.fonttype": 42})
CMAP = LinearSegmentedColormap.from_list("div", ["#4f86c6", "#a9cbef", "#ececec", "#f3b99a", "#d9706a"])
ACTS = [("realloc_s_small", "sensor realloc. small (N6)"), ("realloc_s_large", "sensor realloc. large (N6)"),
        ("headdrop_20", "head-drop L=20 (N6)"), ("realloc_s_small_headdrop_20", "realloc. + head-drop (N6)"),
        ("tighten_camera_realloc_s_large", "camera tighter + realloc. (N6)"), ("cam_rate_60", "camera rate 60 % (app.)"),
        ("ran_cam_ul40", "camera UL cap 40 % (RAN)"), ("ran_ctrl_grant", "robot UL grant (RAN)"),
        ("ran_ctrl_grant_realloc_s_small_headdrop_20", "robot grant + realloc. + head-drop"),
        ("cam_rate_60_ran_ctrl_grant", "robot grant + camera rate")]
KP = [("ctrl_miss", "(a) Robot deadline misses"), ("cam_late", "(b) Camera late frames"), ("fresh_viol", "(c) Sensor freshness violations")]
rows = [r for r in csv.DictReader(open(CSV)) if r["status"] == "ok"]
acc = defaultdict(list)
for r in rows:
    acc[((float(r["camera_mbps"]), int(r["n_sensors"]), float(r["parent_mbps"])), r["action"])].append(r)
W = sorted({w for w, _ in acc})
mean = lambda w, a, k: st.mean(float(r[k]) for r in acc[(w, a)])
fig, axs = plt.subplots(1, 3, figsize=(7.16, 3.3), sharey=True, gridspec_kw={"wspace": 0.06})
for ax, (k, title) in zip(axs, KP):
    M = [[mean(w, a, k) - mean(w, "none", k) for w in W] for a, _ in ACTS]
    im = ax.imshow(M, cmap=CMAP, vmin=-1, vmax=1, aspect="auto")
    if k == "cam_late":
        for i, row in enumerate(M):
            for j, v in enumerate(row):
                if v > 0.10:
                    ax.plot(j, i, marker="o", ms=2.2, color="#3a3a3a")
    ax.set_title(title, fontsize=7.6)
    ax.set_xticks(range(len(W))); ax.set_xticklabels([f"{w[0]:g}/{w[1]}/{w[2]:g}" for w in W], rotation=90)
    ax.set_xticks([x - 0.5 for x in range(1, len(W))], minor=True); ax.set_yticks([y - 0.5 for y in range(1, len(ACTS))], minor=True)
    ax.grid(which="minor", color="white", lw=0.6); ax.tick_params(which="minor", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
axs[0].set_yticks(range(len(ACTS))); axs[0].set_yticklabels([n for _, n in ACTS])
axs[1].set_xlabel("workload (camera Mbit/s / sensors / N6 capacity Mbit/s)", labelpad=4)
cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.015)
cb.set_label("change vs. no action (violation ratio)", fontsize=7); cb.ax.tick_params(labelsize=6.5)
fig.savefig(HERE.parent / "fig_harm.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_harm.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_harm")

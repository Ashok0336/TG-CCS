#!/usr/bin/env python3
"""Fig. (RQ1): change of each service's violation ratio under each corrective action relative to inaction, per
workload (R4: healthy start, one disturbance per workload; means over 5 repetitions). Diverging scale: blue =
improved, grey = unchanged, red = worse. The robot is not shown: 0 deadline misses in every R4 run. A dot marks a service that was healthy without action (violation <= 0.05)
and degrades by more than 0.10 under the action (collateral harm).
Data: results_r4_2026-12-22/results.csv (measured). Outputs ../fig_harm.pdf/.png"""
import csv, statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
CSV = HERE.parents[2] / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r4_2026-12-22/results.csv"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 8.0, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "xtick.labelsize": 5.6, "ytick.labelsize": 6.8, "pdf.fonttype": 42})
CMAP = LinearSegmentedColormap.from_list("div", ["#4f86c6", "#a9cbef", "#ececec", "#f3b99a", "#d9706a"])
ACTS = [("realloc_cam", "realloc. to camera (N6)"), ("realloc_s_small", "realloc. to sensors, small (N6)"),
        ("realloc_s_large", "realloc. to sensors, large (N6)"), ("headdrop_20", "head-drop L=20 (N6)"),
        ("realloc_s_small_headdrop_20", "realloc. + head-drop (N6)"), ("cam_rate_60", "camera rate 60 % (app.)"),
        ("ran_mmtc_ul40", "mMTC UL cap 40 % (RAN)"), ("ran_embb_ul60", "eMBB UL min. 60 % (RAN)"),
        ("ran_mmtc_ul40_cam_rate_60", "mMTC cap + camera rate"), ("realloc_cam_cam_rate_60", "realloc. camera + camera rate"),
        ("ran_mmtc_ul40_headdrop_20", "mMTC cap + head-drop")]
KP = [("cam_late", "(a) Camera late frames"), ("fresh_viol", "(b) Sensor freshness violations")]   # robot: 0 misses in every R4 run
DSHORT = {"D1_n6_capacity_drop": "D1", "D2_sensor_burst": "D2", "D3_camera_surge_n6": "D3", "D4_camera_surge_radio": "D4"}
rows = [r for r in csv.DictReader(open(CSV)) if r["status"] == "ok"]
acc = defaultdict(list); dist = {}
for r in rows:
    w = (float(r["camera_mbps"]), int(r["n_sensors"]), float(r["parent_mbps"]), float(r["bg_ul_mbps"]))
    acc[(w, r["action"])].append(r); dist[w] = DSHORT[r["disturbance"]]
W = sorted({w for w, _ in acc}, key=lambda w: (dist[w], w))
mean = lambda w, a, k: st.mean(float(r[k]) for r in acc[(w, a)])
lab = lambda w: f"{dist[w]} {w[0]:g}/{w[1]}/{w[2]:g}" + (f"+{w[3]:g}" if w[3] else "")
fig, axs = plt.subplots(1, 2, figsize=(7.16, 3.4), sharey=True, gridspec_kw={"wspace": 0.06})
for ax, (k, title) in zip(axs, KP):
    M = [[mean(w, a, k) - mean(w, "none", k) for w in W] for a, _ in ACTS]
    im = ax.imshow(M, cmap=CMAP, vmin=-1, vmax=1, aspect="auto")
    for i, (a, _) in enumerate(ACTS):
        for j, w in enumerate(W):
            if mean(w, "none", k) <= 0.05 and M[i][j] > 0.10:
                ax.plot(j, i, marker="o", ms=2.0, color="#3a3a3a")
    ax.set_title(title, fontsize=7.6)
    ax.set_xticks(range(len(W))); ax.set_xticklabels([lab(w) for w in W], rotation=90, fontsize=5.4)
    ax.set_xticks([x - 0.5 for x in range(1, len(W))], minor=True); ax.set_yticks([y - 0.5 for y in range(1, len(ACTS))], minor=True)
    ax.grid(which="minor", color="white", lw=0.6); ax.tick_params(which="minor", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
axs[0].set_yticks(range(len(ACTS))); axs[0].set_yticklabels([n for _, n in ACTS])
fig.supxlabel("workload (disturbance, camera Mbit/s / sensors / N6 capacity Mbit/s [+ background UL])", fontsize=7, y=-0.13)
cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.015)
cb.set_label("change vs. no action (violation ratio)", fontsize=7); cb.ax.tick_params(labelsize=6.5)
fig.savefig(HERE.parent / "fig_harm.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_harm.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_harm")

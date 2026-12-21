#!/usr/bin/env python3
"""Fig.: RAN action levels (campaign R3-RAN grid, 300 runs: 10 actions x 6 test workloads x 5 repetitions).
(a) robot deadline-miss ratio, (b) camera late-frame ratio, (c) robot survival breaches per minute;
one dot per workload (mean over 5 repetitions), bar = mean over workloads. Measured data only.
Data: industrial_traffic/results_r3_ran_grid_2026-12-11/results.csv. Outputs ../fig_grid.pdf/.png"""
import csv, statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text

HERE = Path(__file__).resolve().parent
CSV = HERE.parents[2] / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_grid_2026-12-11/results.csv"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.2, "axes.titlesize": 8.0, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.4, "xtick.labelsize": 6.9, "ytick.labelsize": 7.0,
                     "pdf.fonttype": 42})
INK, GRID, GREY = "#3a3a3a", "#d9d9d9", "#a6a6a6"
C_GRANT = C_CAM = C_SENS = "#ee9a5f"                    # all RAN actions: RAN colour of fig_domain
ORDER = [("none", "no action", GREY),
         ("grid_ctrl_grant_p10_g5", "robot grant 5 PRB / 10 slots", C_GRANT),
         ("grid_ctrl_grant_p10_g20", "robot grant 20 PRB / 10 slots", C_GRANT),
         ("grid_ctrl_grant_p20_g10", "robot grant 10 PRB / 20 slots", C_GRANT),
         ("grid_cam_ul20", "camera UL cap 20 %", C_CAM), ("grid_cam_ul30", "camera UL cap 30 %", C_CAM),
         ("grid_cam_ul50", "camera UL cap 50 %", C_CAM), ("grid_cam_ul60", "camera UL cap 60 %", C_CAM),
         ("grid_sens_ul_min10", "sensor UL min. 10 %", C_SENS), ("grid_sens_ul_min30", "sensor UL min. 30 %", C_SENS)]
rows = [r for r in csv.DictReader(open(CSV)) if r["status"] == "ok"]
win = 9.0                                                   # analysis window per run [s]
acc = defaultdict(lambda: defaultdict(list))
for r in rows:
    w = (r["camera_mbps"], r["n_sensors"], r["parent_mbps"])
    acc[r["action"]][w].append((float(r["ctrl_miss"]), float(r["cam_late"]), float(r["ctrl_breaches"]) * 60 / win))
fig, axs = plt.subplots(1, 3, figsize=(7.16, 3.0), sharey=True, gridspec_kw={"wspace": 0.12, "width_ratios": [1, 1, 1]})
for j, (ax, title, xl, xmax) in enumerate(zip(axs, ["(a) Robot misses", "(b) Camera late frames", "(c) Robot survival breaches"],
                                           ["deadline-miss ratio", "late-frame ratio", "breaches per minute"], [1.0, 1.0, None])):
    for k, (a, lab, c) in enumerate(ORDER):
        vals = [st.mean(x[j] for x in v) for v in acc[a].values()]
        ax.barh(k, st.mean(vals), height=0.62, color=c, alpha=0.35, lw=0)
        ax.scatter(vals, [k + (i - 2.5) * 0.06 for i in range(len(vals))], s=7, color=c, lw=0, zorder=3)
        ax.text(max(vals) + (0.03 if xmax else 15), k, f"{st.mean(vals):.2f}" if xmax else f"{st.mean(vals):.0f}",
                va="center", fontsize=6.4)
    ax.set_title(title); ax.set_xlabel(xl)
    ax.set_xlim(0, (xmax or 1) * 1.18 if xmax else max(st.mean(x[2] for v in acc[a].values() for x in v) for a, _, _ in ORDER) * 1.35)
    ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axs[0].set_yticks(range(len(ORDER))); axs[0].set_yticklabels([l for _, l, _ in ORDER]); axs[0].invert_yaxis()
fig.savefig(HERE.parent / "fig_grid.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_grid.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_grid", len(rows), "runs")

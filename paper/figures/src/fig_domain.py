#!/usr/bin/env python3
"""Fig.: does the domain of the action matter? (R3-RAN, measured)
(a) robot (motion-control) deadline-miss ratio under each of the 19 actions: one dot per workload (mean over
    5 repetitions), bar = mean over the 18 workloads; colour = action domain.
(b) share of each service's one-way delay per path segment without action (per-packet telemetry, mean over
    workloads; ranges are given in the caption / results_r3_ran_rq.md).
Data: industrial_traffic/results_r3_ran_2026-12-13/{results.csv,telemetry}. Outputs ../fig_domain.pdf/.png"""
import sys, statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tgccs"))
from tgccs.data import load_rows, build_units, load_segment_shares
from tgccs.actions import CATALOGUE, enable_ran_actions

D = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_2026-12-13"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.2, "axes.titlesize": 8.2, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.6, "xtick.labelsize": 7.0, "ytick.labelsize": 6.8,
                     "pdf.fonttype": 42})
INK, GRID, NEUTRAL = "#3a3a3a", "#d9d9d9", "#a6a6a6"
C_N6, C_RAN, C_APP, C_X, C_UPF = "#5b9bd5", "#ee9a5f", "#5fb98e", "#e8b84d", "#e6a0bd"
DOM = [("none", NEUTRAL), ("N6 only", C_N6), ("application (+N6)", C_APP), ("RAN only", C_RAN), ("RAN + N6/app", C_X)]
NAMES = {"none": "no action", "realloc_s_small": "sensor realloc. small", "realloc_s_large": "sensor realloc. large",
         "headdrop_5": "head-drop L=5", "headdrop_20": "head-drop L=20", "headdrop_100": "head-drop L=100",
         "realloc_s_small_headdrop_20": "realloc. + head-drop", "tighten_camera": "camera queue tighter",
         "tighten_camera_realloc_s_large": "camera tighter + realloc.", "cam_rate_60": "camera rate 60 %",
         "cam_rate_60_headdrop_20": "camera rate + head-drop", "ran_ctrl_grant": "robot UL grant",
         "ran_cam_ul40": "camera UL cap 40 %", "ran_ctrl_grant_cam_ul40": "robot grant + camera cap",
         "ran_sens_ul_min20": "sensor UL min 20 %", "cam_rate_60_ran_ctrl_grant": "robot grant + camera rate",
         "ran_ctrl_grant_realloc_s_small": "robot grant + realloc.", "ran_ctrl_grant_headdrop_20": "robot grant + head-drop",
         "ran_ctrl_grant_realloc_s_small_headdrop_20": "robot grant + realloc. + head-drop"}


def domain(a):
    c = CATALOGUE[a]
    if a == "none":
        return "none"
    if c.ran:
        return "RAN + N6/app" if (c.uses_realloc or c.uses_discard or c.uses_app) else "RAN only"
    return "application (+N6)" if c.uses_app else "N6 only"


enable_ran_actions()
units = build_units(load_rows([D / "results.csv"]))
acc = defaultdict(list)
for (w, _), u in units.items():
    for a, o in u.items():
        acc[(w, a)].append(o.y["control"])
W = sorted({w for (w, _) in units}, key=lambda w: w.label())
order = [n for d, _ in DOM for n in CATALOGUE if domain(n) == d]

fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.16, 3.75), gridspec_kw={"width_ratios": [1.55, 1.0], "wspace": 0.62})
col = dict(DOM)
for k, a in enumerate(order):
    vals = [st.mean(acc[(w, a)]) for w in W]
    c = col[domain(a)]
    ax.barh(k, st.mean(vals), height=0.62, color=c, alpha=0.35, lw=0)
    ax.scatter(vals, [k + (j - 8.5) * 0.022 for j in range(len(vals))], s=5, color=c, lw=0, zorder=3)
    ax.text(max(vals) + 0.03, k, f"{st.mean(vals):.2f}", va="center", ha="left", fontsize=6.4, color=INK)
ax.set_yticks(range(len(order))); ax.set_yticklabels([NAMES[a] for a in order])
ax.invert_yaxis(); ax.set_xlim(0, 1.05)
ax.set_xlabel("robot deadline-miss ratio (one dot per workload)")
ax.set_title("(a) Robot misses under each action")
ax.legend([Patch(fc=c, alpha=0.7) for _, c in DOM], [d for d, _ in DOM], loc="lower center", bbox_to_anchor=(0.32, -0.33),
          ncol=3, frameon=False, fontsize=6.8, handlelength=1.1, columnspacing=0.9)

sh = load_segment_shares(D / "telemetry")
svcs = [("control", "robot\n(motion control)"), ("camera", "camera\n(remote video)"), ("sensors", "sensors\n(monitoring)")]
for k, (s, lab) in enumerate(svcs):
    left = 0.0
    for seg, c in (("RAN", C_RAN), ("UPF", C_UPF), ("N6", C_N6)):
        v = [sh[(w, "none")][s].get(seg, 0.0) for w in W if (w, "none") in sh and s in sh[(w, "none")]]
        m = st.mean(v)
        bx.barh(k, m, left=left, height=0.55, color=c, lw=0)
        if m > 0.06:
            bx.text(left + m / 2, k, f"{m:.2f}", ha="center", va="center", fontsize=6.8, color="white", fontweight="bold")
        left += m
bx.set_yticks(range(3)); bx.set_yticklabels([l for _, l in svcs]); bx.invert_yaxis()
bx.set_xlim(0, 1.03); bx.set_xlabel("share of delay, no action")
bx.set_title("(b) Where the delay is")
bx.legend([Patch(fc=c) for c in (C_RAN, C_UPF, C_N6)], ["RAN", "UPF", "N6"], loc="lower center", bbox_to_anchor=(0.5, -0.33),
          ncol=3, frameon=False, fontsize=6.8, handlelength=1.1)
for a_ in (ax, bx):
    a_.grid(axis="x", color=GRID, lw=0.5); a_.set_axisbelow(True)
    for sp in ("top", "right"):
        a_.spines[sp].set_visible(False)
fig.savefig(HERE.parent / "fig_domain.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_domain.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_domain", len(W), "workloads", len(order), "actions")

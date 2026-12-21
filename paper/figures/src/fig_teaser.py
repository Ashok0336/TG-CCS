#!/usr/bin/env python3
"""Fig. (teaser): fixing one service without breaking another (measured).
(a) R3-RAN campaign, mean over 18 workloads x 5 repetitions: robot deadline misses and camera late frames
    without action, with the obvious N6 fix (large sensor reallocation) and with a RAN robot grant.
(b) closed loop, RAN-contention scenario: robot misses per second, mean over 5 runs, no action vs TG-CCS.
Data: results_r3_ran_2026-12-13/results.csv, tgccs/results_closed_loop_r3. Outputs ../fig_teaser.pdf/.png"""
import csv, json, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CSV = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_2026-12-13/results.csv"
CL = REPO / "tgccs/results_closed_loop_r3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.2, "axes.titlesize": 8.0, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.4, "xtick.labelsize": 6.9, "ytick.labelsize": 6.9,
                     "pdf.fonttype": 42})
INK, GRID, GREY, C_N6, C_RAN, C_TG = "#1b1b1b", "#d9d9d9", "#8a8a8a", "#2a78d6", "#eb6834", "#2a78d6"
rows = [r for r in csv.DictReader(open(CSV)) if r["status"] == "ok"]
acts = [("none", "no action", GREY), ("realloc_s_large", "obvious fix:\nN6 reallocation", C_N6), ("ran_ctrl_grant", "RAN robot\ngrant", C_RAN)]
fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.16, 2.35), gridspec_kw={"width_ratios": [1.0, 1.25], "wspace": 0.38})
w = 0.36
for k, (a, lab, c) in enumerate(acts):
    rr = [r for r in rows if r["action"] == a]
    rm, cl = st.mean(float(r["ctrl_miss"]) for r in rr), st.mean(float(r["cam_late"]) for r in rr)
    ax.bar(k - w / 2 - 0.01, rm, w, color=c, lw=0)
    ax.bar(k + w / 2 + 0.01, cl, w, color=c, alpha=0.45, lw=0, hatch="////", edgecolor="white")
    ax.text(k - w / 2 - 0.01, rm + 0.02, f"{rm:.2f}", ha="center", va="bottom", fontsize=6.6)
    ax.text(k + w / 2 + 0.01, cl + 0.02, f"{cl:.2f}", ha="center", va="bottom", fontsize=6.6)
ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l, _ in acts]); ax.set_ylim(0, 1.08)
ax.set_ylabel("violation ratio")
ax.set_title("(a) The obvious fix is in the wrong domain")
from matplotlib.patches import Patch
ax.legend([Patch(fc=INK), Patch(fc=INK, alpha=0.45, hatch="////", ec="white")], ["robot misses", "camera late frames"],
          loc="upper right", fontsize=6.6, frameon=False, handlelength=1.2)
for lab, name, col, ls in (("none", "no action", GREY, "-"), ("rule", "intuitive N6 rule", "#e87ba4", ":"), ("tgccs", "TG-CCS", C_TG, "-")):
    rs = [json.loads(f.read_text()) for f in sorted(CL.glob(f"ran_contention_{lab}_r*_result.json"))]
    ts = [s["t"] for s in rs[0]["series"]]
    m = [st.mean(r["series"][i]["control_miss"] for r in rs) for i in range(len(ts))]
    bx.plot(ts, m, color=col, lw=1.5, ls=ls, label=f"{name} ({len(rs)} runs)")
    ev = rs[0]["events"][0]["t"]
bx.axvline(ev, color=INK, lw=0.8, ls=":")
bx.text(ev + 0.6, 0.66, "camera load\n10 -> 35 Mbit/s", fontsize=6.5, va="center")
bx.set_ylim(-0.03, 1.05); bx.set_xlabel("time [s]"); bx.set_ylabel("robot deadline misses")
bx.set_title("(b) Live: TG-CCS fixes the robot")
bx.legend(loc="center right", fontsize=6.6, frameon=False, bbox_to_anchor=(1.0, 0.42))
for a_ in (ax, bx):
    a_.grid(axis="y", color=GRID, lw=0.5); a_.set_axisbelow(True)
    for sp in ("top", "right"):
        a_.spines[sp].set_visible(False)
fig.savefig(HERE.parent / "fig_teaser.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_teaser.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_teaser")

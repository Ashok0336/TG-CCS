#!/usr/bin/env python3
"""Fig. (RQ2): what the telemetry gate changes. Per disturbance, mean regret of TG-CCS with and without the gate,
(a) in R4 (6-fold workload CV) and (b) on the 12 new R5 workloads (models fitted and calibrated on R4 only); the
label above each pair gives the number of test runs in which the gate changed the decision. Without the gate, the
simultaneous certificate covers every admissible action and certifies none, so TG-CCS keeps the base configuration.
Data: tgccs/results_r4/r4_report.json, tgccs/results_r5/r5_report.json and the campaign result tables (measured).
Outputs ../fig_gate.pdf/.png"""
import csv, json, statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a",
                     "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f", "font.family": "DejaVu Sans",
                     "font.size": 7.0, "axes.titlesize": 8.0, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "pdf.fonttype": 42})
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
IT = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic"
DIST = [("D1_n6_capacity_drop", "D1\nN6 drop"), ("D2_sensor_burst", "D2\nsensor burst"),
        ("D3_camera_surge_n6", "D3\ncamera, N6"), ("D4_camera_surge_radio", "D4\ncamera, radio")]


def label_map(run):
    """workload label (camera/sensors/parent/background, as in the reports) -> disturbance"""
    m = {}
    for r in csv.DictReader(open(IT / run / "results.csv")):
        cam, ns, p, bg = float(r["camera_mbps"]), int(r["n_sensors"]), float(r["parent_mbps"]), float(r["bg_ul_mbps"])
        lab = f"cam{cam:g}_s{ns}_p{p:g}" + (f"_b{bg:g}" if bg else "")
        m[lab] = r["disturbance"]
    return m


def per_dist(report, run):
    R = json.load(open(report))["full_cv"]["results"]; lm = label_map(run)
    g, n = R["TG-CCS"], R["TG-CCS without gate"]
    out = defaultdict(lambda: {"with": [], "without": [], "changed": 0, "n": 0})
    for dg, dn, rg, rn in zip(g["decisions"], n["decisions"], g["regret"], n["regret"]):
        d = out[lm[dg[0]]]
        d["with"].append(rg); d["without"].append(rn); d["n"] += 1; d["changed"] += dg[3] != dn[3]
    return out


panels = [("(a) R4, 6-fold CV (24 workloads)", per_dist(REPO / "tgccs/results_r4/r4_report.json", "results_r4_2026-12-22")),
          ("(b) R5, new workloads (12)", per_dist(REPO / "tgccs/results_r5/r5_report.json", "results_r5_2026-12-22"))]
fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.5), sharey=True, gridspec_kw={"wspace": 0.06})
bw = 0.36
for ax, (title, D) in zip(axs, panels):
    for j, (d, lab) in enumerate(DIST):
        v = D[d]
        a, b = st.mean(v["with"]), st.mean(v["without"])
        ax.bar(j - bw / 2, a, bw * 0.95, color="#4f86c6", label="TG-CCS (with gate)" if j == 0 else None)
        ax.bar(j + bw / 2, b, bw * 0.95, color="#bdbdbd", label="TG-CCS without gate" if j == 0 else None)
        ax.text(j, max(a, b) + 0.05, f"{v['changed']}/{v['n']}", ha="center", fontsize=6.2, color="#3a3a3a")
    ax.set_xticks(range(len(DIST))); ax.set_xticklabels([l for _, l in DIST], fontsize=6)
    ax.set_title(title); ax.set_ylim(0, 1.45)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axs[0].set_ylabel("mean regret")
axs[0].legend(fontsize=6, frameon=False, loc="upper left")
axs[1].text(3.45, 1.42, "label: decisions changed\nby the gate / test runs", fontsize=5.8, ha="right", va="top", color="#5a5a5a")
fig.savefig(HERE.parent / "fig_gate.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_gate.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
for title, D in panels:
    print(title, {d: (round(st.mean(v["with"]), 2), round(st.mean(v["without"]), 2), f"{v['changed']}/{v['n']}") for d, v in D.items()})

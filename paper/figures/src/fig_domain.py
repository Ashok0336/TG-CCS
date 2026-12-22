#!/usr/bin/env python3
"""Fig. (RQ2): where the threatened service's delay arises and which action domain fixes it (R4, measured).
(a) threatened service's violation ratio without action and with the best action of each domain, per disturbance
    (mean over the 6 workloads of the disturbance; per workload the best action of the domain, mean over 5
    repetitions). Camera for D1, D3, D4; sensors for D2.
(b) share of the threatened service's one-way delay that arises in N6 (per-packet telemetry of the no-action runs,
    one dot per workload); dashed line = gate threshold gamma = 0.5.
Data: industrial_traffic/results_r4_2026-12-22/{results.csv, w/*/telemetry}. Outputs ../fig_domain.pdf/.png"""
import csv, sys, statistics as st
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
RUN = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r4_2026-12-22"
sys.path.insert(0, str(REPO / "tgccs"))
from tgccs.data import load_rows, workload_of, load_segment_shares_r4   # noqa: E402

DOMAIN = {"realloc_cam": "N6", "realloc_s_small": "N6", "realloc_s_large": "N6", "headdrop_20": "N6",
          "realloc_s_small_headdrop_20": "N6", "cam_rate_60": "application", "realloc_cam_cam_rate_60": "application",
          "ran_mmtc_ul40": "RAN", "ran_embb_ul60": "RAN", "ran_mmtc_ul40_cam_rate_60": "cross-domain",
          "ran_mmtc_ul40_headdrop_20": "cross-domain"}
DOMS = [("none", "no action", "#bdbdbd"), ("N6", "best N6 action", "#4f86c6"), ("application", "best application action", "#e5a54b"),
        ("RAN", "best RAN action", "#8c6bb1"), ("cross-domain", "best cross-domain action", "#5aa469")]
DIST = [("D1_n6_capacity_drop", "D1 N6 drop\n(camera)", "cam_late"), ("D2_sensor_burst", "D2 sensor\nburst (sensors)", "fresh_viol"),
        ("D3_camera_surge_n6", "D3 camera surge\n(N6-limited)", "cam_late"), ("D4_camera_surge_radio", "D4 camera surge\n(radio-limited)", "cam_late")]
SVC = {"cam_late": "camera", "fresh_viol": "sensors"}

raw = [r for r in csv.DictReader(open(RUN / "results.csv")) if r["status"] == "ok"]
acc, dist = defaultdict(list), {}
for r in raw:
    w = (r["workload_id"])
    acc[(w, r["action"])].append(r); dist[w] = r["disturbance"]
mean = lambda w, a, k: st.mean(float(r[k]) for r in acc[(w, a)])
shares = load_segment_shares_r4(RUN, load_rows([str(RUN / "results.csv")]))
wobj = {r["workload_id"]: workload_of(r) for r in load_rows([str(RUN / "results.csv")])}

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.5), gridspec_kw={"width_ratios": [1.7, 1], "wspace": 0.28})
bw = 0.16
for j, (d, dl, k) in enumerate(DIST):
    ws = sorted(w for w in dist if dist[w] == d)
    for i, (dom, _, col) in enumerate(DOMS):
        acts = ["none"] if dom == "none" else [a for a, x in DOMAIN.items() if x == dom]
        v = st.mean(min(mean(w, a, k) for a in acts) for w in ws)
        ax1.bar(j + (i - 2) * bw, max(v, 0.008), bw * 0.92, color=col)
        ax1.text(j + (i - 2) * bw, v + 0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=4.9, rotation=90)
ax1.set_xticks(range(len(DIST))); ax1.set_xticklabels([dl for _, dl, _ in DIST], fontsize=6)
ax1.set_ylabel("threatened service's violation ratio"); ax1.set_ylim(0, 1.25); ax1.set_yticks([0, .2, .4, .6, .8, 1])
ax1.set_title("(a) Best reachable outcome per action domain")
ax1.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in DOMS], labels=[n for _, n, _ in DOMS],
           fontsize=5.8, frameon=False, loc="upper center", ncol=3, handlelength=1.0, columnspacing=0.8, bbox_to_anchor=(0.5, 1.0))
for sp in ("top", "right"):
    ax1.spines[sp].set_visible(False); ax2.spines[sp].set_visible(False)

for j, (d, dl, k) in enumerate(DIST):
    ws = sorted(w for w in dist if dist[w] == d)
    ys = [shares[(wobj[w], "none")][SVC[k]].get("N6", 0.0) for w in ws if (wobj[w], "none") in shares]
    xs = [j + (i - (len(ys) - 1) / 2) * 0.07 for i in range(len(ys))]
    ax2.scatter(xs, ys, s=10, color="#4f86c6", zorder=3)
ax2.axhline(0.5, ls="--", lw=0.8, color="#7a7a7a"); ax2.text(3.45, 0.52, "gate threshold", fontsize=5.8, ha="right", color="#5a5a5a")
ax2.set_xticks(range(len(DIST))); ax2.set_xticklabels([d.split("_")[0] for d, _, _ in DIST])
ax2.set_ylim(0, 1); ax2.set_ylabel("N6 share of the delay (no action)")
ax2.set_title("(b) Where the delay arises")
fig.savefig(HERE.parent / "fig_domain.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_domain.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_domain")

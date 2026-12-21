#!/usr/bin/env python3
"""Fig. (RQ5): decision quality of every method on the test workloads: mean regret with 95 % workload-clustered
bootstrap CI (10,000 resamples). Panels: R3-RAN fixed split, R3-RAN 6-fold CV (log scale), R2 fixed split,
R2 6-fold CV (linear). Data: tgccs/results_{r3_ran_fixedsplit,r3_ran_cv6,offline_fixedsplit,offline_cv6}.json.
Outputs ../fig_decision.pdf/.png"""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text

HERE = Path(__file__).resolve().parent
T = HERE.parents[2] / "tgccs"
sys.path.insert(0, str(T))
from tgccs.stats_extra import boot_ci

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 7.8, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.2, "xtick.labelsize": 6.6, "ytick.labelsize": 6.9,
                     "pdf.fonttype": 42})
M = [("no action", "no action", "#a6a6a6"), ("intuitive rule", "intuitive rule (N6)", "#e6a0bd"),
     ("intuitive rule (with RAN grant)", "intuitive rule + RAN grant", "#e8b84d"),
     ("model only (no gate, no conformal, no pruning)", "model only", "#5fb98e"),
     ("learned policy (k-NN)", "learned policy (k-NN)", "#9a8ee0"),
     ("per-action conformal gate (OpenTwin-style)", "per-action conformal gate", "#ee9a5f"), ("TG-CCS", "TG-CCS", "#5b9bd5")]
P = [("results_r3_ran_fixedsplit.json", "(a) R3-RAN, fixed split", True), ("results_r3_ran_cv6.json", "(b) R3-RAN, 6-fold CV", True),
     ("results_offline_fixedsplit.json", "(c) R2, fixed split", False), ("results_offline_cv6.json", "(d) R2, 6-fold CV", False)]
fig, axs = plt.subplots(1, 4, figsize=(7.16, 2.5), sharey=True, gridspec_kw={"wspace": 0.34})
for ax, (f, title, logx) in zip(axs, P):
    R = json.load(open(T / f))["results"]
    for k, (key, lab, c) in enumerate(M):
        if key not in R or (not logx and key == "intuitive rule (with RAN grant)"):
            continue
        r = R[key]; m = sum(r["regret"]) / len(r["regret"]); lo, hi = boot_ci(r["regret"], [d[0] for d in r["decisions"]])
        fl = 0.02 if logx else 0.0
        ax.plot([max(lo, fl), max(hi, fl)], [k, k], color=c, lw=1.6, solid_capstyle="round")
        ax.scatter([max(m, fl)], [k], s=26, color=c, zorder=3, edgecolor="white", lw=0.6)
        acted = sum(r["acted"]) / len(r["acted"])
        ax.text(1.02, k, f"{acted:.0%}", transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=5.9, color="#555555", clip_on=False)
    ax.set_title(title, fontsize=7.4)
    if logx:
        ax.set_xscale("log"); ax.set_xlim(0.02, 3e4)
    else:
        ax.set_xlim(0, 1.25)
    ax.set_xlabel("mean regret" + (" (log)" if logx else ""))
    ax.grid(axis="x", color="#d9d9d9", lw=0.5); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axs[0].set_yticks(range(len(M))); axs[0].set_yticklabels([l for _, l, _ in M]); axs[0].invert_yaxis()
# right of each panel: fraction of test runs in which the method acted (explained in the caption)
fig.savefig(HERE.parent / "fig_decision.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_decision.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_decision")

#!/usr/bin/env python3
"""Fig. (RQ6): robustness to model error (R3-RAN, 6-fold CV, 90 test runs per point, eps = 0.3, alpha = 0.1).
(a) same-run collateral-violation rate with 95 % Clopper-Pearson CI per degraded predictor; dashed = alpha.
(b) mean regret (log). Data: tgccs/results_stress_r3_ran_cv6.md (measured). Outputs ../fig_stress.pdf/.png"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text
from scipy.stats import beta

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / "tgccs/results_stress_r3_ran_cv6.md"
N, ALPHA = 90, 0.1
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 7.8, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.2, "xtick.labelsize": 6.6, "ytick.labelsize": 6.9,
                     "pdf.fonttype": 42})
M = [("model only (no gate, no conformal, no pruning)", "model only", "#5fb98e", "^"),
     ("per-action conformal gate (OpenTwin-style)", "per-action conformal gate", "#ee9a5f", "s"), ("TG-CCS", "TG-CCS", "#5b9bd5", "o")]
SHORT = {"fitted (reference)": "fitted (reference)", "capacity over-estimated 30% (eta=1.3)": "N6 capacity +30 %",
         "capacity under-estimated 30% (eta=0.7)": "N6 capacity -30 %", "camera delay outside N6 ignored (d_v0=0)": "camera delay ignored",
         "camera delay outside N6 doubled (d_v0=0.06)": "camera delay doubled", "RAN: camera side effect ignored": "RAN camera effect ignored",
         "RAN: effects 50% too optimistic": "RAN effects 50 % optimistic"}
data, preds = {}, []
for line in SRC.read_text().splitlines():
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) >= 8 and c[0] in SHORT:
        if c[0] not in preds:
            preds.append(c[0])
        data[(c[0], c[1])] = (float(c[2]), float(c[5]))           # regret, same-run violation


def cp(k):
    return (beta.ppf(0.025, k, N - k + 1) if k > 0 else 0.0, beta.ppf(0.975, k + 1, N - k) if k < N else 1.0)


fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.16, 2.7), sharey=True, gridspec_kw={"wspace": 0.08, "width_ratios": [1.3, 1]})
for m, (key, lab, col, mk) in enumerate(M):
    for k, pr in enumerate(preds):
        reg, v = data[(pr, key)]; y = k + (m - 1) * 0.24
        lo, hi = cp(round(v * N))
        ax.plot([lo, hi], [y, y], color=col, lw=1.0)
        ax.scatter([v], [y], marker=mk, s=18, color=col, zorder=3, label=lab if k == 0 else None)
        bx.scatter([max(reg, 0.03)], [y], marker=mk, s=18, color=col, zorder=3)
ax.axvline(ALPHA, color="#3a3a3a", lw=1.0, ls=(0, (3, 2)))
ax.axvspan(0, ALPHA, color="#eef3fb", zorder=0)
ax.set_xlim(0, 0.26); ax.set_xlabel("same-run collateral-violation rate")
ax.set_title("(a) Collateral violations")
bx.set_xscale("log"); bx.set_xlim(0.02, 1e4); bx.set_xlabel("mean regret (log)"); bx.set_title("(b) Regret")
ax.set_yticks(range(len(preds))); ax.set_yticklabels([SHORT[p] for p in preds]); ax.invert_yaxis()
for a_ in (ax, bx):
    a_.grid(axis="x", color="#d9d9d9", lw=0.5); a_.set_axisbelow(True)
    for sp in ("top", "right"):
        a_.spines[sp].set_visible(False)
from matplotlib.lines import Line2D
h, l = ax.get_legend_handles_labels()
h.append(Line2D([], [], color="#3a3a3a", lw=1.0, ls=(0, (3, 2)))); l.append(r"promised risk level $\alpha$ = 0.1")
fig.legend(h, l, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.07), fontsize=6.7, frameon=False, handletextpad=0.3)
fig.savefig(HERE.parent / "fig_stress.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_stress.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_stress", len(preds), "predictors")

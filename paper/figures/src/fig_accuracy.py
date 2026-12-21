#!/usr/bin/env python3
"""Fig. (RQ4): prediction accuracy on held-out workloads (R3-RAN, 6-fold workload CV).
(a-c) predicted vs measured change of each service's violation ratio for every (test run, action), colour =
action domain; (d) Kendall's tau between predicted and measured cost of the 19 actions per test run.
Measured data and the fitted model only. Outputs ../fig_accuracy.pdf/.png"""
import sys, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text
import matplotlib.ticker
from matplotlib.lines import Line2D
from scipy.stats import kendalltau

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tgccs"))
from tgccs.actions import CATALOGUE, enable_ran_actions
from tgccs.config import Params
from tgccs.data import load_rows
from tgccs.evaluate import cv_folds, mean_outcomes, measure
from tgccs.predictor import Predictor
from tgccs.selector import threatened_service
from tgccs import SERVICES

CSV = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_2026-12-13/results.csv"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 7.8, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.2, "xtick.labelsize": 6.6, "ytick.labelsize": 6.6,
                     "pdf.fonttype": 42})
DOM = {"N6": "#5b9bd5", "application": "#5fb98e", "RAN": "#ee9a5f", "RAN + N6/app.": "#e8b84d"}


def domain(a):
    c = CATALOGUE[a]
    if c.ran:
        return "RAN + N6/app." if (c.uses_realloc or c.uses_discard or c.uses_app) else "RAN"
    return "application" if c.uses_app else "N6"


enable_ran_actions()
p = Params(); rows = load_rows([CSV]); acts = list(CATALOGUE)
pts = {i: [] for i in SERVICES}; taus = []
for parts in cv_folds(rows, acts, 6):
    pr = Predictor().fit([o.row for u in parts["train"].values() for a, o in u.items() if not CATALOGUE[a].ran])
    pr.fit_ran(parts["train"], [a for a in acts if CATALOGUE[a].ran])
    truth = mean_outcomes(parts["test"])
    for (w, _), u in parts["test"].items():
        y0 = u["none"]; p0 = pr.predict(w, "none", y0); i0 = threatened_service(y0, p)
        for a in acts:
            if a == "none":
                continue
            pa = pr.predict(w, a, y0)
            for i in SERVICES:
                pts[i].append((u[a].y[i] - y0.y[i], pa[i] - p0[i], domain(a)))
        pc = [pr.predicted_cost(pr.predict(w, a, y0), a, p, y0.breaches, y0.y["control"]) for a in acts]
        mc = [measure(truth[w], a, i0, p)[3] for a in acts]
        taus.append(kendalltau(pc, mc).statistic)

fig, axs = plt.subplots(1, 4, figsize=(7.16, 1.95), gridspec_kw={"wspace": 0.42, "width_ratios": [1, 1, 1, 1.05]})
names = {"control": "(a) Robot", "camera": "(b) Camera", "sensors": "(c) Sensors"}
for ax, i in zip(axs[:3], SERVICES):
    for d, c in DOM.items():
        xs = [m for m, q, dd in pts[i] if dd == d]; ys = [q for m, q, dd in pts[i] if dd == d]
        ax.scatter(xs, ys, s=3, color=c, alpha=0.35, lw=0, rasterized=True)
    ax.plot([-1, 1], [-1, 1], color="#3a3a3a", lw=0.8, ls=(0, (3, 2)))
    mae = st.mean(abs(m - q) for m, q, _ in pts[i])
    ax.text(0.04, 0.96, f"MAE {mae:.3f}", transform=ax.transAxes, va="top", fontsize=6.6)
    ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05)
    ax.set_title(names[i]); ax.set_xlabel("measured change")
    ax.set_xticks([-1, 0, 1]); ax.set_yticks([-1, 0, 1])
axs[0].set_ylabel("predicted change")
ax = axs[3]
ax.hist(taus, bins=[x / 20 for x in range(8, 21)], color="#5b9bd5", alpha=0.8, edgecolor="white", lw=0.5)
ax.axvline(st.mean(taus), color="#3a3a3a", lw=1.0, ls=(0, (3, 2)))
ax.text(st.mean(taus) + 0.02, ax.get_ylim()[1] * 0.95, f"mean {st.mean(taus):.2f}", ha="left", va="top", fontsize=6.6)
ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
ax.set_title("(d) Ranking of actions"); ax.set_xlabel(r"Kendall's $\tau$ per test run"); ax.set_ylabel("test runs")
for a_ in axs:
    for sp in ("top", "right"):
        a_.spines[sp].set_visible(False)
fig.legend([Line2D([], [], marker="o", ls="", color=c, ms=4) for c in DOM.values()], list(DOM), ncol=4, loc="upper center",
           bbox_to_anchor=(0.4, 1.12), frameon=False, fontsize=6.8, handletextpad=0.3)
fig.savefig(HERE.parent / "fig_accuracy.pdf", bbox_inches="tight", pad_inches=0.02, dpi=300, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_accuracy.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_accuracy; tau mean", round(st.mean(taus), 3), "n", len(taus))

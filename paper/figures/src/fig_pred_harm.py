#!/usr/bin/env python3
"""Fig. (RQ3): predicted vs. measured change of the violation ratio of (a) the sensors and (b) the camera under
every non-RAN and RAN action, on held-out workloads (R4, 6-fold workload CV as in the Results; the model of each
fold is fitted on that fold's training workloads only). One dot per workload and action (mean over 5 repetitions).
Points below the diagonal are under-predicted (the action was worse than predicted); the camera reallocation is
highlighted; a small jitter (0.015) separates overlapping points. Data: results_r4_2026-12-22/results.csv (measured). Outputs ../fig_pred_harm.pdf/.png"""
import os, sys, statistics as st
from collections import defaultdict
from pathlib import Path
os.environ.setdefault("TGCCS_CAMPAIGN", "r4")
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
from tgccs.evaluate import cv_folds, setup_r4                      # noqa: E402
from tgccs.data import load_rows                                    # noqa: E402
from tgccs.predictor import Predictor                               # noqa: E402
from tgccs.actions import CATALOGUE                                 # noqa: E402

setup_r4()
import random
JIT = random.Random(7)
DOM = {"N6": ("#4f86c6", "N6"), "app": ("#e5a54b", "application"), "ran": ("#8c6bb1", "RAN / cross-dom.")}


def dom(a):
    x = CATALOGUE[a]
    if x.ran:
        return "ran"
    if x.kind == "app":
        return "app"
    return "N6"


rows = load_rows([str(RUN / "results.csv")])
actions = list(CATALOGUE)
pts = {"sensors": defaultdict(list), "camera": defaultdict(list)}
for parts in cv_folds(rows, actions, 6):
    pr = Predictor().fit([o.row for u in parts["train"].values() for x, o in u.items() if not CATALOGUE[x].ran])
    pr.fit_ran(parts["train"], [x for x in actions if CATALOGUE[x].ran])
    for (w, _), u in parts["test"].items():
        y0 = u["none"]; p0 = pr.predict(w, "none", y0)
        for x in actions:
            if x == "none":
                continue
            px = pr.predict(w, x, y0)
            for i in pts:
                pts[i][(w.label(), x)].append((px[i] - p0[i], u[x].y[i] - y0.y[i]))

fig, axs = plt.subplots(1, 2, figsize=(7.16, 3.0), gridspec_kw={"wspace": 0.25})
for ax, (i, title) in zip(axs, (("sensors", "(a) Sensors"), ("camera", "(b) Camera"))):
    ax.fill_between([-1.05, 1.05], [-1.05, 1.05], [1.05, 1.05], color="#f6dcd8", alpha=0.6, lw=0, zorder=0)
    ax.plot([-1.05, 1.05], [-1.05, 1.05], color="#8a8a8a", lw=0.8, ls="--", zorder=1)
    for (wl, x), v in pts[i].items():
        p = st.mean(a for a, _ in v); m = st.mean(b for _, b in v)
        jx, jy = JIT.uniform(-0.015, 0.015), JIT.uniform(-0.015, 0.015)
        p, m = p + jx, m + jy
        col = DOM[dom(x)][0]
        if x == "realloc_cam":
            ax.scatter(p, m, s=22, facecolor="none", edgecolor="#c0392b", lw=1.1, zorder=4)
        else:
            ax.scatter(p, m, s=9, color=col, alpha=0.75, lw=0, zorder=3)
    ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.05, 1.05); ax.set_aspect("equal")
    ax.set_xlabel("predicted change of violation ratio"); ax.set_title(title)
    ax.text(-0.98, 0.93, "worse than predicted", fontsize=6, color="#a04030", va="top")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axs[0].set_ylabel("measured change of violation ratio")
h = [plt.Line2D([], [], marker="o", ls="", color=c, ms=4, label=l) for c, l in DOM.values()]
h.append(plt.Line2D([], [], marker="o", ls="", mfc="none", mec="#c0392b", ms=5, label="camera realloc. (N6)"))
axs[0].legend(handles=h, fontsize=5.8, frameon=False, loc="lower right", bbox_to_anchor=(1.04, 0.08), handletextpad=0.2, borderaxespad=0.1)
fig.savefig(HERE.parent / "fig_pred_harm.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_pred_harm.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
n = len(pts["sensors"]); bad = sum(1 for (wl, x), v in pts["sensors"].items()
                                  if st.mean(b for _, b in v) - st.mean(a for a, _ in v) > 0.3)
rc = [st.mean(b for _, b in v) - st.mean(a for a, _ in v) for (wl, x), v in pts["sensors"].items() if x == "realloc_cam"]
print(f"wrote fig_pred_harm; {n} points; sensor under-prediction > 0.3: {bad}; realloc_cam mean under-prediction {st.mean(rc):.2f} over {len(rc)}")

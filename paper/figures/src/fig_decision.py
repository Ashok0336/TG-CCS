#!/usr/bin/env python3
"""Fig. (RQ4): regret and same-run safety violations per method, (a) R4 6-fold CV over 24 workloads, (b) R5
confirmatory test on 12 new workloads (models fitted and calibrated on R4 only). Regret: mean over workloads with
95 % workload-bootstrap CI; violations: share of test runs in which a healthy service's tolerance was exceeded,
with Clopper-Pearson CI; dashed line = alpha = 0.1.
Data: tgccs/results_r4/r4_report.json, tgccs/results_r5/r5_report.json (measured). Outputs ../fig_decision.pdf/.png"""
import json, random, statistics as st
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import beta
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a",
                     "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f", "font.family": "DejaVu Sans",
                     "font.size": 7.0, "axes.titlesize": 8.0, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "pdf.fonttype": 42})
HERE = Path(__file__).resolve().parent
T = HERE.parents[2] / "tgccs"
METHODS = [("intuitive rule", "intuitive rule", "#d9706a"), ("model only (no gate, no conformal)", "model only", "#e5a54b"),
           ("learned policy (k-NN)", "k-NN policy", "#8c6bb1"), ("per-action conformal gate (OpenTwin-style)", "per-action conformal", "#5aa469"),
           ("TG-CCS", "TG-CCS", "#4f86c6"), ("no action", "no action", "#9e9e9e")]


def stats(path, same_key):
    d = json.load(open(path)); R = d["full_cv"]["results"]; rnd = random.Random(1); out = {}
    for m, _, _ in METHODS:
        g = defaultdict(list)
        for dd, v in zip(R[m]["decisions"], R[m]["regret"]):
            g[dd[0]].append(v)
        w = [st.mean(v) for v in g.values()]
        bs = sorted(st.mean(rnd.choices(w, k=len(w))) for _ in range(10000))
        k, n = same_key(d, m)
        lo = beta.ppf(0.025, k, n - k + 1) if k else 0.0; hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
        out[m] = (st.mean(w), bs[249], bs[9749], k / n, lo, hi)
    return out


def same_r4(d, m):
    n = len(d["full_cv"]["results"][m]["viol"]); return round(d["cv_same_run_viol"][m] * n), n


def same_r5(d, m):
    return tuple(d["e2"][m]["runs"])


panels = [("(a) R4, 6-fold CV (24 workloads)", stats(T / "results_r4/r4_report.json", same_r4)),
          ("(b) R5, new workloads (12)", stats(T / "results_r5/r5_report.json", same_r5))]
fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.6), sharey=True, gridspec_kw={"wspace": 0.08})
for ax, (title, S) in zip(axs, panels):
    for m, lab, col in METHODS:
        reg, rlo, rhi, v, vlo, vhi = S[m]
        ax.errorbar(v, reg, xerr=[[v - vlo], [vhi - v]], yerr=[[reg - rlo], [rhi - reg]], fmt="o", ms=4.5, color=col,
                    ecolor=col, elinewidth=0.8, capsize=1.5, label=lab, zorder=3)
    ax.axvline(0.1, ls="--", lw=0.8, color="#7a7a7a"); ax.text(0.105, 1.62, r"$\alpha$", fontsize=7, color="#5a5a5a")
    ax.set_xlim(-0.02, 1.0); ax.set_ylim(0, 1.75); ax.set_title(title)
    ax.set_xlabel("same-run safety violations (share of test runs)")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axs[0].set_ylabel("mean regret (workloads)")
axs[0].legend(fontsize=6, frameon=False, loc="upper right")
fig.savefig(HERE.parent / "fig_decision.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_decision.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_decision")

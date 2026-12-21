#!/usr/bin/env python3
"""Fig.: price and value of the collateral guarantee (R3-RAN, 6-fold workload CV, 90 test runs per point).
Top: same-run collateral-violation rate (the quantity Theorem 1 bounds by alpha) vs tolerance epsilon, with
95 % Clopper-Pearson intervals; bottom: regret. One column per risk level alpha.
Data: tgccs/results_sweep_r3_ran_cv6.md (measured). Outputs ../fig_tradeoff.pdf/.png"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text
from scipy.stats import beta

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / "tgccs/results_sweep_r3_ran_cv6.md"
N = 90
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.4, "axes.titlesize": 8.2, "axes.titleweight": "bold",
                     "axes.labelsize": 7.6, "xtick.labelsize": 7.0, "ytick.labelsize": 7.0, "pdf.fonttype": 42})
INK, GRID = "#3a3a3a", "#d9d9d9"
# (label, regret column, same-run violation column, colour, marker, linestyle) - fixed categorical order
M = [("TG-CCS", 4, 6, "#5b9bd5", "o", "-"),
     ("per-action conformal gate", 13, 15, "#ee9a5f", "s", "--"),
     ("model only (no guarantee)", 10, 12, "#5fb98e", "^", "-."),
     ("intuitive rule + RAN grant", 16, 18, "#e8b84d", "D", ":")]

rows = []
for line in SRC.read_text().splitlines():
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) >= 19 and c[0].replace(".", "").isdigit():
        rows.append([float(x) for x in c[:19]])
alphas = sorted({r[1] for r in rows})


def cp(k, n=N):
    lo = beta.ppf(0.025, k, n - k + 1) if k > 0 else 0.0
    hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return lo, hi


fig, axs = plt.subplots(2, len(alphas), figsize=(7.16, 4.4), sharex=True, sharey="row",
                        gridspec_kw={"hspace": 0.12, "wspace": 0.08})
for j, al in enumerate(alphas):
    rs = sorted([r for r in rows if r[1] == al], key=lambda r: r[0])
    eps = list(range(len(rs)))                     # the epsilon grid at equal spacing (design points)
    EPS = [r[0] for r in rs]
    ax = axs[0, j]
    ax.axhspan(0, al, color="#eef3fb", zorder=0)
    ax.axhline(al, color=INK, lw=1.0, ls=(0, (3, 2)), zorder=1)
    for k, (lab, _, vc, col, mk, ls) in enumerate(M):
        v = [r[vc] for r in rs]
        dx = (k - 1.5) * 0.15                      # dodge the four methods so error bars do not overlap
        lo_hi = [cp(round(x * N)) for x in v]
        ax.errorbar([e + dx for e in eps], v, yerr=[[x - lo for x, (lo, _) in zip(v, lo_hi)], [hi - x for x, (_, hi) in zip(v, lo_hi)]],
                    color=col, marker=mk, ms=3.4, lw=1.2, ls=ls, elinewidth=0.6, capsize=1.3, label=lab, zorder=3)
    ax.set_title(rf"risk level $\alpha$ = {al:g}", loc="center")
    ax.set_ylim(0, 0.52)
    ax = axs[1, j]
    for lab, rc, _, col, mk, ls in M:
        ax.plot(eps, [max(r[rc], 0.05) for r in rs], color=col, marker=mk, ms=3.4, lw=1.2, ls=ls, zorder=3)
    ax.set_yscale("log"); ax.set_ylim(0.04, 2e4)
    ax.set_xlabel(r"collateral tolerance $\epsilon$")
    ax.set_xticks(eps); ax.set_xticklabels([f"{e:g}" for e in EPS]); ax.set_xlim(-0.45, len(eps) - 0.55)
for ax in axs.flat:
    ax.grid(axis="y", color=GRID, lw=0.5); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axs[0, 0].set_ylabel("collateral violations\n(share of test runs)")
axs[1, 0].set_ylabel("regret (cost units, log)")
h, l = axs[0, 0].get_legend_handles_labels()
from matplotlib.lines import Line2D
h.append(Line2D([], [], color=INK, lw=1.0, ls=(0, (3, 2)))); l.append(r"promised risk level $\alpha$")
fig.legend(h, l, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.04), frameon=False, fontsize=7.0, handlelength=2.6)
fig.savefig(HERE.parent / "fig_tradeoff.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_tradeoff.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_tradeoff from", SRC, "rows", len(rows))

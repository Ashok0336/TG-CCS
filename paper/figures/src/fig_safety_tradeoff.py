#!/usr/bin/env python3
"""Safety vs regret of TG-CCS (6-fold workload cross-validation on the counterfactual campaign).
(a) regret vs collateral tolerance epsilon, one line per risk level alpha; rule and model-only as references
(b) same-run collateral-violation rate (the quantity Theorem thm:safety bounds) of the rule, the model alone
    and TG-CCS for the fitted predictor and four deliberately degraded predictors (alpha = 0.1)
Outputs ../fig_safety_tradeoff.pdf and .png
"""
import statistics as st
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tgccs"))
from tgccs.config import Params                      # noqa: E402
from tgccs.data import load_rows                     # noqa: E402
from tgccs.evaluate import run, cv_folds, merge_cv, R2_ACTIONS   # noqa: E402
from tgccs.predictor import Predictor                # noqa: E402

CSV = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_campaign_r2_3gpp/results.csv"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7})
SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]          # categorical slots 1-3, fixed order
MARK = ["o", "s", "^"]
INK, MUTED = "#2b2b2b", "#8a8a85"
MODEL_ONLY = "model only (no gate, no conformal, no pruning)"
rows = load_rows([CSV])


def cv(p, truth="mean", mk=None):
    return merge_cv([run(rows, R2_ACTIONS, p, parts=pt, invariance=False, truth_mode=truth, make_predictor=mk)
                     for pt in cv_folds(rows, R2_ACTIONS, 6)])


def eps(e):
    return {"control": e, "camera": e, "sensors": e}


EPS = [0.05, 0.1, 0.2, 0.3, 0.4]
ALPHAS = [0.05, 0.1, 0.2]
reg = {a: [] for a in ALPHAS}
ref = None
for a in ALPHAS:
    for e in EPS:
        out = cv(Params(alpha=a, epsilon=eps(e)))
        reg[a].append(st.mean(out["results"]["TG-CCS"]["regret"]))
        ref = ref or out
rule_reg = st.mean(ref["results"]["intuitive rule"]["regret"])
model_reg = st.mean(ref["results"][MODEL_ONLY]["regret"])
none_reg = st.mean(ref["results"]["no action"]["regret"])

from tgccs.stress import DEGRADATIONS                # noqa: E402
SHORT = {"fitted (reference)": "fitted", "capacity over-estimated 30% (eta=1.3)": "capacity\n+30 %",
         "capacity under-estimated 30% (eta=0.7)": "capacity\n-30 %", "camera delay outside N6 ignored (d_v0=0)": "camera\n$d_v^0$=0",
         "camera delay outside N6 doubled (d_v0=0.06)": "camera\n$d_v^0$x3"}
ALPHA_B = 0.1
viol = {m: [] for m in ("intuitive rule", MODEL_ONLY, "TG-CCS")}
for name, deg in DEGRADATIONS.items():
    out = cv(Params(alpha=ALPHA_B, epsilon=eps(0.3)), truth="unit", mk=lambda tr, d=deg: d(Predictor().fit(tr)))
    for m in viol:
        viol[m].append(st.mean(out["results"][m]["viol"]))

fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.4), gridspec_kw={"width_ratios": [1.35, 1]})
ax = axs[0]
for k, a in enumerate(ALPHAS):
    ax.plot(EPS, reg[a], color=SERIES[k], lw=2, marker=MARK[k], ms=4.5, label=f"TG-CCS, $\\alpha$={a}")
for y, lab, ls in ((none_reg, "no action", ":"), (rule_reg, "intuitive rule", "--"), (model_reg, "model only (no guarantee)", "-.")):
    ax.axhline(y, color=MUTED, lw=1, ls=ls)
    ax.text(EPS[-1], y + 0.02, lab, color=INK, ha="right", va="bottom", fontsize=6)
ax.set_xlabel("collateral tolerance $\\epsilon$ (violation-ratio increase)")
ax.set_ylabel("mean regret (lower is better)")
ax.set_title("(a) price of the safety guarantee", fontsize=7)
ax.set_ylim(0, max(none_reg, max(max(v) for v in reg.values())) * 1.18)
ax.legend(fontsize=6, frameon=False, loc="center left")

ax = axs[1]
w = 0.26
xs = list(range(len(DEGRADATIONS)))
labels = {"intuitive rule": "intuitive rule", MODEL_ONLY: "model only", "TG-CCS": "TG-CCS"}
for k, m in enumerate(viol):
    pos = [x + (k - 1) * w for x in xs]
    col = MUTED if m == "intuitive rule" else SERIES[k - 1]
    ax.bar(pos, viol[m], w * 0.92, color=col, label=labels[m])
    for x, v in zip(pos, viol[m]):
        if v == 0:
            ax.text(x, 0.002, "0", ha="center", va="bottom", fontsize=5.5, color=INK)
ax.axhline(ALPHA_B, color=INK, lw=1, ls="--")
ax.text(xs[-1] + 0.45, ALPHA_B + 0.003, f"bound $\\alpha$={ALPHA_B}", color=INK, ha="right", va="bottom", fontsize=6)
ax.set_xticks(xs); ax.set_xticklabels([SHORT[n] for n in DEGRADATIONS], fontsize=5.8)
ax.set_ylabel("collateral-violation rate\n(same run, $\\epsilon$=0.3)")
ax.set_title("(b) predictor stress test: violations stay below $\\alpha$", fontsize=7)
ax.set_ylim(0, 0.12)
ax.legend(fontsize=6, frameon=False, loc="upper left", ncol=3)

for ax in axs:
    ax.grid(axis="y", lw=0.3, alpha=0.5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
fig.tight_layout(w_pad=1.2)
OUT = HERE.parent
fig.savefig(OUT / "fig_safety_tradeoff.pdf", bbox_inches="tight", pad_inches=0.02)
fig.savefig(OUT / "fig_safety_tradeoff.png", dpi=300, bbox_inches="tight", pad_inches=0.02)
print("regret", {a: [round(x, 3) for x in v] for a, v in reg.items()}, "rule", round(rule_reg, 3), "model", round(model_reg, 3), "none", round(none_reg, 3))
print("violation", {k: [round(x, 3) for x in v] for k, v in viol.items()})

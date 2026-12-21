#!/usr/bin/env python3
"""Fig.: TG-CCS flow diagram (Section 5.7): offline calibration from the counterfactual campaign and the online
decision loop (observe, threat test, telemetry gate, regime pruning, predict, certify, select, actuate, verify).
Pure diagram, no data. Outputs ../fig_flow.pdf/.png."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Rectangle

OUT = Path(__file__).resolve().parent.parent
plt.rcParams.update({"font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans", "pdf.fonttype": 42})

INK, GREY, RED, BLUE, GREEN, ORANGE, PURPLE = "#1b1b1b", "#333333", "#c62828", "#1565c0", "#2e7d32", "#ef6c00", "#6a1b9a"
OFF_BG, ON_BG = "#eef3fb", "#fdf1ef"

Y0, Y1 = -0.5, 71.5
fig, ax = plt.subplots(figsize=(7.16, 7.16 * (Y1 - Y0) / 100))
ax.set_xlim(0, 100); ax.set_ylim(Y0, Y1); ax.axis("off")


def box(x0, y0, x1, y1, title, body="", fc="white", ec=INK, tc=INK, lw=1.3, fs_t=7.2, fs_b=6.2):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=1.0",
                                fc=fc, ec=ec, lw=lw, zorder=3))
    cx = (x0 + x1) / 2
    if body:
        ax.text(cx, y1 - 2.0, title, ha="center", va="center", fontsize=fs_t, fontweight="bold", color=tc, zorder=5)
        ax.text(cx, (y0 + y1 - 2.6) / 2, body, ha="center", va="center", fontsize=fs_b, color=GREY, zorder=5,
                linespacing=1.2)
    else:
        ax.text(cx, (y0 + y1) / 2, title, ha="center", va="center", fontsize=fs_t, fontweight="bold", color=tc,
                zorder=5, linespacing=1.15)


def diamond(cx, cy, hw, hh, text, ec=INK):
    ax.add_patch(Polygon([(cx - hw, cy), (cx, cy + hh), (cx + hw, cy), (cx, cy - hh)], closed=True, fc="white",
                         ec=ec, lw=1.3, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=6.6, fontweight="bold", zorder=5, linespacing=1.1)


def arrow(p, q, color=INK, lw=1.3, ls="-", ms=9):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw, ls=ls,
                                 shrinkA=0, shrinkB=0, zorder=4))


def path(pts, color=INK, lw=1.3, ls="-", ms=9):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=4, solid_capstyle="butt")
    arrow(pts[-2], pts[-1], color=color, lw=lw, ls=ls, ms=ms)


def label(x, y, s, color=INK, ha="center", fs=6.8, bg="white"):
    ax.text(x, y, s, ha=ha, va="center", fontsize=fs, fontweight="bold", color=color, zorder=6,
            bbox=dict(fc=bg, ec="none", pad=0.15))


# ------------------------------------------------------------------ lanes
ax.add_patch(Rectangle((0.3, 56.5), 99.4, 14.6, fc=OFF_BG, ec="none", zorder=0))
ax.text(1.2, 69.8, "OFFLINE  (once, from the counterfactual campaign)", fontsize=7.6, fontweight="bold", color=BLUE,
        va="center")
ax.add_patch(Rectangle((0.3, 0.0), 99.4, 55.6, fc=ON_BG, ec="none", zorder=0))
ax.text(1.2, 54.3, "ONLINE  (every observation window W)", fontsize=7.6, fontweight="bold", color=RED, va="center")

# ------------------------------------------------------------------ offline pipeline
OY0, OY1 = 57.8, 67.4
off = [(1.5, 19.5, "Campaign", "every action x\nworkload x 5 reps"),
       (22.5, 39.5, "Split", "train / calibration\n/ test (held out)"),
       (42.5, 59.5, "Fit the model", r"$F(\cdot;\eta)$, RAN" + "\n" + r"effects $\xi$ (train)"),
       (62.5, 79.5, "Calibrate", r"scores $S^{(j)}\rightarrow\hat q$" + "\n(calibration set)"),
       (82.5, 98.5, "Frozen model", r"$F,\ \xi,\ \hat q,\ s_i$" + "\nused online")]
for x0, x1, t, b in off:
    box(x0, OY0, x1, OY1, t, b, ec=BLUE, tc=BLUE)
for (x0, x1, *_), (n0, *_) in zip(off[:-1], off[1:]):
    arrow((x1, (OY0 + OY1) / 2), (n0, (OY0 + OY1) / 2), color=BLUE)

# ------------------------------------------------------------------ online: row A (detect and gate)
AY = 45.5
box(1.5, AY - 4.5, 16.5, AY + 4.5, "Observe " + r"$\mathbf{x}_t$", "loads, shares " + r"$\sigma$" + ",\nKPM, backlogs")
diamond(26.0, AY, 7.5, 6.0, "$i_0$\nthreatened?")
arrow((16.5, AY), (18.5, AY))
box(37.0, AY - 4.5, 51.0, AY + 4.5, "Gate (Eq. 9)", "dominant\nsegment " + r"$s^\star$", ec=PURPLE,
    tc=PURPLE)
arrow((33.5, AY), (37.0, AY)); label(35.2, AY + 1.8, "yes", fs=6.2, bg=ON_BG)
br = [(51.5, "N6: all actions", ORANGE), (AY, "RAN: RAN or app", RED),
      (39.5, "UPF: " + r"$\varnothing$" + ", report", GREY)]
for y, t, c in br:
    box(56.0, y - 2.3, 72.5, y + 2.3, t, ec=c, tc=c, fs_t=6.6)
    path([(51.0, AY), (53.5, AY), (53.5, y), (56.0, y)], color=c)
box(77.0, AY - 1.0, 98.5, AY + 7.6, "Regime pruning", "Prop. 1; drop actions\nwithout an estimate " + r"$\xi$",
    ec=GREEN, tc=GREEN)
path([(72.5, 51.5), (77.0, 51.5)], color=ORANGE)
path([(72.5, AY), (74.8, AY), (74.8, 47.5), (77.0, 47.5)], color=RED)
# no -> wait for the next window
path([(26.0, AY - 6.0), (26.0, 37.6), (9.0, 37.6), (9.0, AY - 4.5)])
label(17.5, 37.6, "no: next window", fs=6.2, bg=ON_BG)

# ------------------------------------------------------------------ online: row B (predict, certify, select, act)
BY0, BY1 = 18.0, 32.0
box(77.0, BY0, 98.5, BY1, "Predict", r"$\hat y_i(a)=F_i+\xi_i(a)$" + "\nfor all candidates\nand all services")
box(53.5, BY0, 73.5, BY1, "Certify top-$k$", r"$\hat\Delta_i(a)+s_i\hat q\leq\epsilon_i$" +
    "\n" + r"for all $i\neq i_0$" + "\n(Theorem 1)", ec=RED, tc=RED)
box(30.0, BY0, 50.0, BY1, "Select " + r"$a^\star$", r"min $\hat J(a)+\kappa(a)$" + "\nover safe actions\n" + r"and $\varnothing$")
box(1.5, BY0, 26.5, BY1, "Actuate " + r"$a^\star$", "RAN: E2 xApp (50 ms)\nN6: ONOS, OVSDB\n(250 ms)\napp: camera rate")
path([(87.75, AY - 1.0), (87.75, BY1)], color=GREEN)
arrow((77.0, 25.0), (73.5, 25.0)); arrow((53.5, 25.0), (50.0, 25.0)); arrow((30.0, 25.0), (26.5, 25.0))
# UPF/other branch -> select (nothing to actuate)
path([(64.25, 39.5 - 2.3), (64.25, 35.0), (40.0, 35.0), (40.0, BY1)], color=GREY)
# frozen model -> predict and certify
path([(98.9, OY0), (98.9, 50.0)], color=BLUE, ls=(0, (3, 2)), lw=1.2, ms=0.1)
ax.plot([98.9, 98.9], [50.0, 30.0], color=BLUE, ls=(0, (3, 2)), lw=1.2, zorder=4)
arrow((98.9, 30.0), (98.5, 30.0), color=BLUE, ms=0.1)
label(95.2, 55.2, r"$F,\ \xi,\ \hat q$", color=BLUE, fs=6.6, bg=ON_BG)

# ------------------------------------------------------------------ row C: verify loop
box(1.5, 3.0, 36.0, 11.0, "Verify in the next window",
    "if $i_0$ has not recovered, decide again")
arrow((14.0, BY0), (14.0, 11.0))
path([(1.5, 7.0), (0.8, 7.0), (0.8, AY), (1.5, AY)])
ax.text(40.0, 7.0, "Properties of Sec. 4.7 addressed:\n"
        "gate: domain mismatch (P2)\nmodel and pruning: coupling (P1)\n"
        "certification: selection under uncertainty (P3)", fontsize=6.2, color=GREY, va="center",
        ha="left", linespacing=1.25)

fig.savefig(OUT / "fig_flow.pdf", bbox_inches="tight", pad_inches=0.03)
fig.savefig(OUT / "fig_flow.png", dpi=400, bbox_inches="tight", pad_inches=0.03)
print("wrote", OUT / "fig_flow.pdf")

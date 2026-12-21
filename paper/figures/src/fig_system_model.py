#!/usr/bin/env python3
"""Fig.: system model (Section 3). Four panels with the model's quantities:
(a) per-packet timestamps and segment delays, (b) RAN configuration omega as a PRB grid,
(c) N6 configuration theta as queues, (d) 3GPP KPI definitions (deadline/survival, AoI).
Outputs ../fig_system_model.pdf/.png."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle
import numpy as np

OUT = Path(__file__).resolve().parent.parent
plt.rcParams.update({"font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans", "pdf.fonttype": 42,
                     "axes.titlesize": 8.6, "axes.titleweight": "bold", "axes.titlelocation": "left"})

INK, GREY, TAP, EDGE = "#3a3a3a", "#6b6b6b", "#a77bca", "#7a7a7a"
RED, BLUE, GREEN, ORANGE, PURPLE = "#d9706a", "#5f9fd6", "#62b072", "#e9a25a", "#a08ad6"   # line/text colours (soft)
CRED, CBLUE, CGREEN, CGREY = "#f6c4c0", "#c3dcf3", "#c8e8ce", "#f4f4f4"                  # cell / packet fills
LRED, LBLUE, LGREEN = "#fdeeed", "#edf5fc", "#eef8f0"                                      # queue backgrounds


def rbox(ax, x0, y0, x1, y1, fc="white", ec=EDGE, lw=1.0, r=1.2, z=2):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=z))


def arrow(ax, p, q, color=GREY, lw=1.2, ms=9, ls="-", style="-|>", z=4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=ms, color=color, lw=lw, ls=ls,
                                 shrinkA=0, shrinkB=0, zorder=z))


fig = plt.figure(figsize=(7.16, 5.6))
gs = fig.add_gridspec(2, 3, height_ratios=[0.82, 1.35], width_ratios=[1.0, 1.0, 1.05],
                      hspace=0.10, wspace=0.28, left=0.02, right=0.99, top=0.96, bottom=0.05)

# ============================================================ (a) timestamps and segment delays
ax = fig.add_subplot(gs[0, :])
ax.set_xlim(0, 100); ax.set_ylim(-0.5, 29.5); ax.axis("off")
ax.set_title("(a) Per-packet timestamps and segment delays of service $i$", pad=2)
nodes = [("UE", 3, 14, "#fafafa"), ("gNB", 21, 32, "#eef4fd"), ("UPF", 45, 56, "#f3eefc"),
         ("N6 switch", 66, 79, "#fff4e4"), ("Edge", 88, 98, "#e9f7f4")]
NY0, NY1 = 20.5, 28.5
for name, x0, x1, fc in nodes:
    rbox(ax, x0, NY0, x1, NY1, fc=fc)
    ax.text((x0 + x1) / 2, (NY0 + NY1) / 2, name, ha="center", va="center", fontsize=8.4, fontweight="bold", color=INK)
links = [(14, 21, "radio"), (32, 45, "N3"), (56, 66, "N6"), (79, 88, "")]
for a, b, lab in links:
    arrow(ax, (a + (1.8 if a in (14, 56) else 0.6), 24.5), (b - (1.9 if b in (45, 88) else 0.6), 24.5), lw=1.2)
    if lab:
        ax.text((a + b) / 2, 26.3, lab, ha="center", va="bottom", fontsize=7.2, color=GREY)
taps = [(14, r"$t^{\mathrm{UE}}_{i,k}$"), (45, r"$t^{\mathrm{N3}}_{i,k}$"), (56, r"$t^{\mathrm{N6}}_{i,k}$"),
        (88, r"$t^{\mathrm{E}}_{i,k}$")]
TL = 9.0
ax.plot([2, 99], [TL, TL], color=GREY, lw=0.9, zorder=2)
arrow(ax, (97, TL), (99.5, TL), lw=0.9, ms=7)
ax.text(99.5, TL - 1.6, "time", ha="right", va="top", fontsize=6.8, color=GREY)
for x, lab in taps:
    ax.add_patch(Circle((x, 24.5), 0.9, fc=TAP, ec="white", lw=0.8, zorder=6))
    ax.plot([x, x], [23.5, TL], color=TAP, lw=0.8, ls=(0, (2, 2)), alpha=0.8, zorder=1)
    ax.plot([x, x], [TL - 0.9, TL + 0.9], color=GREY, lw=1.0, zorder=3)
    ax.text(x, TL - 1.6, lab, ha="center", va="top", fontsize=8.6)
segs = [(14, 45, r"$d^{\mathrm{RAN}}_{i,k}$", RED, "radio access + N3"),
        (45, 56, r"$d^{\mathrm{UPF}}_{i,k}$", PURPLE, ""),
        (56, 88, r"$d^{\mathrm{N6}}_{i,k}$", ORANGE, "N6 queues")]
for a, b, lab, col, note in segs:
    y = 13.2
    arrow(ax, (a + 0.8, y), (b - 0.8, y), color=col, lw=1.4, ms=7, style="<|-|>")
    ax.text((a + b) / 2, y + 1.0, lab, ha="center", va="bottom", fontsize=9.0, color=col, fontweight="bold")
    if note:
        ax.text((a + b) / 2, y + 4.6, note, ha="center", va="bottom", fontsize=6.6, color=GREY)
arrow(ax, (14.8, 1.6), (87.2, 1.6), color=GREY, lw=1.0, ms=7, style="<|-|>")
ax.text(51, 1.6, r"  end-to-end $d_{i,k}$;  segment share $\sigma^{s}_{i}=\mathbb{E}_W[d^{s}_{i,k}]\,/\,\mathbb{E}_W[d_{i,k}]$  ",
        ha="center", va="center", fontsize=8.0, bbox=dict(fc="white", ec="none", pad=0.2), zorder=5)

# ============================================================ (b) RAN configuration omega (PRB grid)
ax = fig.add_subplot(gs[1, 0])
S, P = 16, 10
ax.set_xlim(0, S); ax.set_ylim(0, P + 0.2)
ax.set_title(r"(b) RAN: $\omega_i=(p^{\min}_i,p^{\max}_i,p^{\mathrm{ded}}_i,T^{\mathrm{g}}_i,G_i)$", pad=4, fontsize=8.0)
Tg, G = 5, 2
for s in range(S):
    for p in range(P):
        if p < G and s % Tg == 0:
            fc, ec = CRED, "white"                      # proactive UL grant, robot slice
        elif 2 <= p < 4:
            fc, ec = CGREEN, "white"                    # sensors: guaranteed minimum share
        elif 4 <= p < 8:
            fc, ec = CBLUE, "white"                     # camera: up to its maximum share
        else:
            fc, ec = CGREY, "white"
        ax.add_patch(Rectangle((s, p), 1, 1, fc=fc, ec=ec, lw=0.6))
ax.plot([0, S], [8, 8], color=BLUE, lw=1.3, ls=(0, (4, 2)))
ax.plot([0, S], [4, 4], color=GREEN, lw=1.3, ls=(0, (4, 2)))
ax.add_patch(FancyArrowPatch((0.5, -0.55), (5.5, -0.55), arrowstyle="<|-|>", mutation_scale=6, color=GREY,
                             lw=1.0, clip_on=False))
ax.text(3.0, -0.9, r"$T^{\mathrm{g}}_{c}$", ha="center", va="top", fontsize=8.0, clip_on=False)
ax.text(S, -0.9, "slot", ha="right", va="top", fontsize=7.2, color=GREY)
ax.set_ylabel("PRB", fontsize=7.2, labelpad=1)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(fc=CBLUE, ec=BLUE, label=r"camera: up to $p^{\max}_v$ (dashed)"),
                   Patch(fc=CGREEN, ec=GREEN, label=r"sensors: at least $p^{\min}_s$ (dashed)"),
                   Patch(fc=CRED, ec=RED, label=r"robot: grant $G_c$ every $T^{\mathrm{g}}_c$")],
          loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=6.6, frameon=False, handlelength=1.2,
          handleheight=0.9, borderaxespad=0, labelspacing=0.3)
ax.set_xticks([]); ax.set_yticks([])
for sp in ax.spines.values():
    sp.set_color("#bbbbbb")

# ============================================================ (c) N6 configuration theta (queues)
ax = fig.add_subplot(gs[1, 1])
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
ax.set_title(r"(c) N6: $\theta_i=(r^{\min}_i,r^{\max}_i,\pi_i,\delta_i)$", pad=4, fontsize=8.0)
queues = [("control  $q_c$", r"strict priority $\pi_c=0$", RED, CRED, LRED, 4, False, 80),
          ("camera  $q_v$", r"$[\,r^{\min}_v,\ r^{\max}_v\,]$", BLUE, CBLUE, LBLUE, 5, False, 52),
          ("sensors  $q_s$", r"head-drop $\delta_s=\mathrm{HD}(L)$:" "\n" r"stale update dropped", GREEN, CGREEN, LGREEN, 5, True, 24)]
QX0, QX1 = 2, 46                                   # queue boxes
HX0, HX1, HY0, HY1 = 64, 80, 36, 64                # HTB scheduler box
ENTRY = {80: 59, 52: 50, 24: 41}                   # distinct entry points on the scheduler box
for name, cfg, col, ccol, lcol, n, hd, y in queues:
    ax.text(QX0, y + 10.5, name, ha="left", va="center", fontsize=7.6, fontweight="bold", color=col)
    ax.text(QX0, y - 9.5, cfg, ha="left", va="top", fontsize=6.8, color=INK, linespacing=1.1)
    ax.add_patch(Rectangle((QX0, y - 5.5), QX1 - QX0, 11, fc=lcol, ec=col, lw=1.0))
    for k in range(n):
        x = QX1 - 1.2 - (k + 1) * 7.6
        stale = hd and k == 0          # head-drop discards the oldest update, at the head
        ax.add_patch(Rectangle((x, y - 4), 6.6, 8, fc="white" if stale else ccol, ec=col, lw=0.9, zorder=3))
        if stale:
            ax.plot([x, x + 6.6], [y - 4, y + 4], color=col, lw=1.0, zorder=4)
            ax.plot([x, x + 6.6], [y + 4, y - 4], color=col, lw=1.0, zorder=4)
    arrow(ax, (QX1 + 1.5, y), (HX0 - 1.0, ENTRY[y]), color=col, lw=1.3, ms=8)
rbox(ax, HX0, HY0, HX1, HY1, fc="#f7f7f7", ec=EDGE, lw=1.1, r=2.0, z=4)
ax.text((HX0 + HX1) / 2, (HY0 + HY1) / 2, "HTB", ha="center", va="center", fontsize=7.4, fontweight="bold",
        color=INK, zorder=5)
arrow(ax, (HX1 + 1.0, 50), (100, 50), color=GREY, lw=1.6, ms=10)
ax.text(91.5, 53, r"$C$", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=INK)
ax.text(91.5, 46.5, "to edge", ha="center", va="top", fontsize=6.6, color=GREY)

# ============================================================ (d) KPIs
sub = gs[1, 2].subgridspec(2, 1, hspace=0.75)
# motion control: deadline misses and survival breach
ax = fig.add_subplot(sub[0])
ax.set_title("(d) Service KPIs (TS 22.104)", pad=4, fontsize=8.0)
k = np.arange(10)
late = np.zeros(10, bool); late[[2, 6, 7]] = True
d = np.where(late, 1.35, 0.55 + 0.25 * np.sin(k * 1.7) ** 2)
for kk, dd, ll in zip(k, d, late):
    ax.plot([kk, kk], [0, dd], color=RED if ll else GREEN, lw=1.4)
    ax.plot(kk, dd, marker="x" if ll else "o", color=RED if ll else GREEN, ms=4.2, mew=1.3)
ax.axhline(1.0, color=GREY, lw=0.9, ls=(0, (4, 2)))
ax.text(9.6, 1.06, r"$D_c=T_c$", ha="right", va="bottom", fontsize=7.0)
ax.annotate("", xy=(5.7, 1.62), xytext=(7.3, 1.62), arrowprops=dict(arrowstyle="-", color=RED, lw=1.2))
ax.text(6.5, 1.7, "survival breach", ha="center", va="bottom", fontsize=6.6, color=RED, fontweight="bold")
ax.text(2, 1.45, "miss", ha="center", va="bottom", fontsize=6.6, color=RED)
ax.set_xlim(-0.6, 9.8); ax.set_ylim(0, 2.25)
ax.set_xticks([]); ax.set_yticks([])
ax.set_ylabel("delay", fontsize=7.0, labelpad=1)
ax.set_xlabel(r"motion control: message $k$ every $T_c$", fontsize=6.8, labelpad=1)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"):
    ax.spines[sp].set_color("#999999")
# sensors: AoI sawtooth
ax = fig.add_subplot(sub[1])
recv = [0.0, 1.0, 2.0, 4.6, 5.6, 6.6, 7.6]           # one late delivery -> AoI exceeds A_s
lat = 0.6
t, a = [], []
for r0, r1 in zip(recv[:-1], recv[1:]):
    tt = np.linspace(r0, r1, 60, endpoint=False)
    t += list(tt); a += list(lat + (tt - r0))
t, a = np.array(t), np.array(a)
A_s = 2.0
ax.plot(t, a, color=GREEN, lw=1.4)
ax.fill_between(t, A_s, a, where=a > A_s, color=CRED, alpha=0.9, lw=0)
ax.axhline(A_s, color=GREY, lw=0.9, ls=(0, (4, 2)))
ax.text(7.55, A_s + 0.08, r"$A_s=T_s+D_s$", ha="right", va="bottom", fontsize=7.0)
ax.text(3.6, 3.25, "violation", ha="center", va="bottom", fontsize=6.6, color=RED, fontweight="bold")
ax.set_xlim(0, 7.6); ax.set_ylim(0, 4.0)
ax.set_xticks([]); ax.set_yticks([])
ax.set_ylabel(r"AoI $\Delta_j(t)$", fontsize=7.0, labelpad=1)
ax.set_xlabel("process sensors: time", fontsize=6.8, labelpad=1)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
for sp in ("left", "bottom"):
    ax.spines[sp].set_color("#999999")

# no metadata (creator, producer, dates, software) in the output files
fig.savefig(OUT / "fig_system_model.pdf", bbox_inches="tight", pad_inches=0.03,
            metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(OUT / "fig_system_model.png", dpi=400, bbox_inches="tight", pad_inches=0.03, metadata={"Software": None})
print("wrote", OUT / "fig_system_model.pdf")

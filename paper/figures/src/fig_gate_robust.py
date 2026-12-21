#!/usr/bin/env python3
"""Fig. (RQ6): robustness of the telemetry gate to clock offsets between the capture points. Offsets of the N3,
N6 and edge capture clocks drawn uniformly in [-d, d] relative to the UE clock, 200 draws per (run, service)
record (222 records). (a) agreement with the exact-clock domain decision per service; (b) rate of RAN<->N6 flips.
Data: tgccs/results_gate_robustness.md (measured telemetry). Outputs ../fig_gate_robust.pdf/.png"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"axes.edgecolor": "#8a8a8a", "xtick.color": "#4a4a4a", "ytick.color": "#4a4a4a", "axes.labelcolor": "#2f2f2f", "text.color": "#2f2f2f"})   # soft greys for axes, ticks and text

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / "tgccs/results_gate_robustness.md"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 7.8, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.labelsize": 7.2, "xtick.labelsize": 6.8, "ytick.labelsize": 6.8,
                     "pdf.fonttype": 42})
rows = []
for line in SRC.read_text().splitlines():
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) == 6 and c[0].replace(".", "").isdigit():
        rows.append([float(x) for x in c])
d = [r[0] for r in rows]
S = [(2, "robot", "#ee9a5f", "o", "-"), (3, "camera", "#9a8ee0", "s", "--"), (4, "sensors", "#5b9bd5", "^", "-."), (1, "all records", "#3a3a3a", "D", ":")]
fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.16, 2.2), gridspec_kw={"wspace": 0.3})
for col, lab, c, mk, ls in S:
    ax.plot(d, [r[col] for r in rows], color=c, marker=mk, ms=3.5, lw=1.3, ls=ls, label=lab)
ax.set_xscale("log"); ax.set_xticks(d); ax.set_xticklabels([f"{x:g}" for x in d])
ax.set_ylim(0.84, 1.005); ax.set_xlabel(r"clock-offset bound $d$ [ms]"); ax.set_ylabel("agreement with exact clocks")
ax.set_title("(a) Gate decision agreement"); ax.legend(fontsize=6.5, frameon=False, loc="lower left")
bx.bar(range(len(d)), [r[5] for r in rows], color="#ee9a5f", width=0.6)
for k, r in enumerate(rows):
    bx.text(k, r[5] + 0.0008, f"{r[5]:.3f}", ha="center", va="bottom", fontsize=6.2)
bx.set_xticks(range(len(d))); bx.set_xticklabels([f"{x:g}" for x in d]); bx.set_ylim(0, 0.037)
bx.set_xlabel(r"clock-offset bound $d$ [ms]"); bx.set_ylabel("RAN ↔ N6 flip rate"); bx.set_title("(b) Domain flips")
for a_ in (ax, bx):
    a_.grid(axis="y", color="#d9d9d9", lw=0.5); a_.set_axisbelow(True)
    for sp in ("top", "right"):
        a_.spines[sp].set_visible(False)
fig.savefig(HERE.parent / "fig_gate_robust.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_gate_robust.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote fig_gate_robust", len(rows))

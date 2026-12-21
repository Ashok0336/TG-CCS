#!/usr/bin/env python3
"""Fig. 3: validation of the N6 enforcement path, from the measured validation runs.
(a) isolated bridge: control-probe delay per policy phase, userspace vs kernel datapath
(b) real 5G path, N6 bottleneck: protected vs bulk-queue probe, 5 runs
(c) same load with the N6 limit lifted (ablation): the delay disappears
Outputs ../fig_validation.pdf and .png
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
QV = HERE.parents[2] / "ci-scripts/yaml_files/5g_rfsimulator/automation/qos_validation"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7})
# soft fills with a slightly darker outline, and darker text colours for value labels
RED, BLUE, GREY = "#f3b5ae", "#a9cdee", "#cfd4d8"
RED_E, BLUE_E, GREY_E = "#d9706a", "#5f9fd6", "#8f979c"
RED_T, BLUE_T, GREY_T = "#c0574f", "#3b7cc0", "#6b7378"
INKS = "#555555"

def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]

def iso(dp, phase):
    d = json.loads((QV / "results_2026-11-19" / dp / f"{phase}.json").read_text())
    x = [r[1] for r in d["ctrl_delays"] if 2 <= r[0] <= 13]
    return pct(x, .5), pct(x, .99)

def probes(folder, run, port):
    d = json.loads((QV / "results_2026-11-23" / folder / f"{run}.json").read_text())
    x = [r[2] for r in d["probes"][port] if 3 <= r[0] <= 13]
    return pct(x, .5), pct(x, .99), len(x)

plt.rcParams.update({"font.size": 7.6, "axes.titlesize": 8.4, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.labelsize": 7.8, "xtick.labelsize": 7.4, "ytick.labelsize": 7.4, "pdf.fonttype": 42})
fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.85), gridspec_kw={"width_ratios": [1.2, 1.25, 0.85]})


def lab(ax, x, y, s, col=INKS):
    ax.text(x, y * 1.35, s, ha="center", va="bottom", fontsize=6.8, fontweight="bold", color=col)


# (a) isolated bridge
ax = axs[0]
phases = [("correct", "correct\nmapping"), ("wrong", "wrong\nmapping"), ("correct2", "correct\nagain")]
w = 0.38
for k, (dp, col, ec, name) in enumerate((("netdev", GREY, GREY_E, "userspace datapath"), ("system", BLUE, BLUE_E, "kernel datapath"))):
    p50 = [iso(dp, ph)[0] for ph, _ in phases]
    p99 = [iso(dp, ph)[1] for ph, _ in phases]
    xs = [i + (k - 0.5) * w for i in range(3)]
    ax.bar(xs, p50, w, color=col, edgecolor=ec, lw=0.7, label=name)
    ax.errorbar(xs, p50, yerr=[[0] * 3, [b - a for a, b in zip(p50, p99)]], fmt="none", ecolor=INKS, lw=0.7, capsize=2)
    if dp == "system":
        for x, v, v99 in zip(xs, p50, p99):
            lab(ax, x, max(v99, v), f"{v:.2f}" if v < 1 else f"{v:.0f}", BLUE_T)
    else:
        lab(ax, xs[1], p99[1], f"{p50[1]:.0f}", GREY_T)
ax.set_yscale("log"); ax.set_ylim(0.01, 8000)
ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l in phases])
ax.set_ylabel("control-probe delay [ms]")
ax.set_title("(a) Isolated bridge")
ax.legend(fontsize=6.8, frameon=False, loc="upper left", handlelength=1.2)

# (b) real 5G path, N6 bottleneck, 5 runs
ax = axs[1]
runs = [f"run{i}" for i in range(1, 6)]
prot = [probes("a4_ue", r, "5202") for r in runs]
bulk = [probes("a4_ue", r, "5201") for r in runs]
xs = list(range(1, 6))
ax.bar([x - 0.19 for x in xs], [p[0] for p in prot], 0.38, color=BLUE, edgecolor=BLUE_E, lw=0.7,
       label=f"protected queue: {min(p[0] for p in prot):.1f}\u2013{max(p[0] for p in prot):.1f} ms")
ax.bar([x + 0.19 for x in xs], [b[0] for b in bulk], 0.38, color=RED, edgecolor=RED_E, lw=0.7,
       label=f"shared bulk queue: \u2248{sum(b[0] for b in bulk) / len(bulk):.0f} ms")
ax.errorbar([x - 0.19 for x in xs], [p[0] for p in prot], yerr=[[0] * 5, [p[1] - p[0] for p in prot]], fmt="none", ecolor=INKS, lw=0.7, capsize=2)
ax.errorbar([x + 0.19 for x in xs], [b[0] for b in bulk], yerr=[[0] * 5, [b[1] - b[0] for b in bulk]], fmt="none", ecolor=INKS, lw=0.7, capsize=2)
ax.set_yscale("log"); ax.set_ylim(1, 8000)
ax.set_xticks(xs); ax.set_xticklabels([f"run {x}" for x in xs])
ax.set_ylabel("one-way delay [ms]")
ax.set_title("(b) Full 5G path, N6 limit on")
ax.legend(fontsize=6.8, frameon=False, loc="upper left", handlelength=1.2)

# (c) ablation: N6 limit lifted under the same load
ax = axs[2]
on = [probes("a4_ue", r, "5201")[0] for r in runs]
off = [probes("a5_ablation", r, "5201")[0] for r in ("run1", "run2", "run3")]
m_on, m_off = sum(on) / len(on), sum(off) / len(off)
ax.bar([0, 1], [m_on, m_off], 0.58, color=[RED, GREY], edgecolor=[RED_E, GREY_E], lw=0.7)
ax.scatter([0] * len(on), on, s=10, color=INKS, edgecolor="white", lw=0.4, zorder=3)
ax.scatter([1] * len(off), off, s=10, color=INKS, edgecolor="white", lw=0.4, zorder=3)
lab(ax, 0, m_on, f"{m_on:.0f} ms", RED_T)
lab(ax, 1, m_off, f"{m_off:.1f} ms", GREY_T)
ax.set_yscale("log"); ax.set_ylim(1, 8000)
ax.set_xticks([0, 1]); ax.set_xticklabels(["N6 limit\non", "N6 limit\nlifted"])
ax.set_ylabel("bulk-queue probe p50 [ms]")
ax.set_title("(c) Same load")

for ax in axs:
    ax.grid(axis="y", which="major", lw=0.4, color="#e3e3e3")
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#888888")
    ax.tick_params(colors="#444444", which="both")
fig.tight_layout(w_pad=1.8)
# no metadata (creator, producer, dates, software) in the output files
fig.savefig(OUT / "fig_validation.pdf", bbox_inches="tight", pad_inches=0.02,
            metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(OUT / "fig_validation.png", dpi=400, bbox_inches="tight", pad_inches=0.02, metadata={"Software": None})
print("wrote", OUT / "fig_validation.pdf")
print("isolated p50 (netdev/system):", [round(iso("netdev", p)[0], 2) for p, _ in phases], [round(iso("system", p)[0], 2) for p, _ in phases])
print("5G path protected p50:", [round(p[0], 2) for p in prot], "bulk p50:", [round(b[0], 1) for b in bulk], "ablation:", [round(o, 2) for o in off])

#!/usr/bin/env python3
"""Fig.: how TG-CCS decides, with measured / real model values only (R3-RAN).
(a) telemetry gate: measured delay share per segment (no action, mean over 18 workloads) vs gamma, and the
    admitted action domain (tgccs.gate.admissible).
(b) action regimes of Proposition 1 (analytical boundaries) with the 18 measured workloads placed at their
    (lambda_s, S) and marked by whether the measured best sensor action lies in the predicted regime family (RQ3).
(c) the conformal safety test on one real observation (workload cam18_s75_p22, repetition 1, a calibration
    workload of the frozen model): for each gated candidate, the predicted collateral harm max_i max(0, D_hat_i),
    the margin s q (frozen q), the tolerance epsilon, the predicted cost, and the MEASURED collateral harm.
Outputs ../fig_method.pdf/.png"""
import sys, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tgccs"))
from tgccs.data import load_rows, build_units, load_segment_shares
from tgccs.freeze import load_frozen
from tgccs.config import Params
from tgccs.selector import candidates, Options
from tgccs.actions import CATALOGUE, affects
from tgccs import regimes, SERVICES

D = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic/results_r3_ran_2026-12-13"
plt.rcParams.update({"font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans", "font.size": 7.2, "pdf.fonttype": 42,
                     "axes.titlesize": 8.2, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "xtick.labelsize": 6.9, "ytick.labelsize": 6.9, "axes.labelsize": 7.4})
INK, GRID, GREY, LINE = "#2f2f2f", "#d9d9d9", "#666666", "#5a5a5a"
C_RAN, C_UPF, C_N6 = "#f4b183", "#eeb3cc", "#9cc3ea"          # soft bar fills
T_RAN, T_N6 = "#c8652e", "#3b7cc0"                             # matching darker text colours
OK, BAD, SEL = "#3f9a63", "#c9544e", "#3b7cc0"
G_L, O_L, R_L = "#e7f5eb", "#fef1df", "#fbe6e5"
P_HARM, P_MARG, P_MARG_EC, P_MEAS = "#7f9dbf", "#e6eef7", "#7f9dbf", "#e07b39"
NAMES = {"cam_rate_60": "camera rate 60 %", "ran_ctrl_grant": "robot UL grant", "ran_cam_ul40": "camera UL cap 40 %",
         "ran_ctrl_grant_cam_ul40": "robot grant + camera cap", "ran_sens_ul_min20": "sensor UL min 20 %",
         "cam_rate_60_ran_ctrl_grant": "robot grant + camera rate", "ran_ctrl_grant_realloc_s_small": "robot grant + realloc.",
         "ran_ctrl_grant_headdrop_20": "robot grant + head-drop", "ran_ctrl_grant_realloc_s_small_headdrop_20": "robot grant + realloc. + head-drop",
         "cam_rate_60_headdrop_20": "camera rate + head-drop"}

frozen, pred = load_frozen(REPO / "tgccs/config/frozen_model_r3_ran.json")
p = Params(alpha=frozen["alpha"], epsilon=frozen["epsilon"], gamma=frozen["gamma"])
units = build_units(load_rows([D / "results.csv"]))
sh = load_segment_shares(D / "telemetry")
W = sorted({w for (w, _) in units}, key=lambda w: w.label())

fig = plt.figure(figsize=(7.16, 5.3))
gs_top = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.0], wspace=0.42, left=0.09, right=0.985, top=0.95, bottom=0.645)
gs_bot = fig.add_gridspec(1, 1, left=0.215, right=0.985, top=0.40, bottom=0.075)

# ---------------------------------------------------------------- (a) telemetry gate (measured shares)
ax = fig.add_subplot(gs_top[0, 0])
svcs = [("control", "robot"), ("camera", "camera"), ("sensors", "sensors")]
for k, (s, lab) in enumerate(svcs):
    left, m = 0.0, {}
    for seg, c in (("RAN", C_RAN), ("UPF", C_UPF), ("N6", C_N6)):
        m[seg] = st.mean(sh[(w, "none")][s].get(seg, 0.0) for w in W)
        ax.barh(k, m[seg], left=left, height=0.55, color=c, edgecolor="white", lw=0.6)
        left += m[seg]
    dom = "all (N6)" if m["N6"] >= p.gamma else "RAN / app"
    ax.text(1.03, k, dom, ha="left", va="center", fontsize=6.8, fontweight="bold",
            color=T_N6 if m["N6"] >= p.gamma else T_RAN, clip_on=False)
ax.axvline(p.gamma, color=LINE, lw=0.9, ls=(0, (3, 2)))
ax.text(1.03, -0.62, "admitted", ha="left", va="bottom", fontsize=6.6, color=GREY, clip_on=False)
ax.set_yticks(range(3)); ax.set_yticklabels([l for _, l in svcs]); ax.invert_yaxis()
ax.set_xlim(0, 1); ax.set_ylim(2.45, -0.65)
ax.set_xlabel("measured share of delay per segment (no action)", labelpad=2)
ax.set_title("(a) Telemetry gate")
ax.legend([Patch(fc=c) for c in (C_RAN, C_UPF, C_N6)] + [Line2D([], [], color=LINE, lw=0.9, ls=(0, (3, 2)))],
          ["RAN", "UPF", "N6", rf"threshold $\gamma$ = {p.gamma:g}"], ncol=4, loc="upper center",
          bbox_to_anchor=(0.5, -0.30), fontsize=6.6, frameon=False, handlelength=1.1, columnspacing=1.0)

# ---------------------------------------------------------------- (b) regimes with the measured workloads
bx = fig.add_subplot(gs_top[0, 1])
b, A_s, T_s, L = regimes.B_SENS, 0.2, 0.1, 20
lam = np.linspace(0, 7, 200)
rho = ((L + 1) * b / A_s + lam * 1e6 * T_s / A_s) / 1e6
lo_y, hi_y = -20, 9
bx.fill_between(lam, lam, hi_y, color=G_L, lw=0)
bx.fill_between(lam, rho, lam, color=O_L, lw=0)
bx.fill_between(lam, lo_y, rho, color=R_L, lw=0)
bx.plot(lam, lam, color=LINE, lw=1.0); bx.plot(lam, rho, color=LINE, lw=1.0, ls=(0, (4, 2)))
fam = {"plenty": lambda c: c.uses_realloc and not c.uses_discard and not c.uses_app,
       "contested": lambda c: c.uses_discard and not c.uses_app, "infeasible": lambda c: c.uses_app}
acc = {}
for (w, _), u in units.items():
    for a, o in u.items():
        acc.setdefault((w, a), []).append(o.y)
M = {k: {i: st.mean(y[i] for y in v) for i in SERVICES} for k, v in acc.items()}
nonran = [a for a in CATALOGUE if not CATALOGUE[a].ran and a != "none" and (W[0], a) in M]
for w in W:
    cap = w.parent_mbps * 1e6 * pred.eta.get(0, 1.0)
    reg, q_ = regimes.classify(w, cap, w.camera_mbps * 1e6 / max(0.05, 1 - 10 * pred.cam_base))
    y0 = M[(w, "none")]
    ok = [a for a in nonran if M[(w, a)]["camera"] - y0["camera"] <= p.epsilon["camera"]]
    lo = min(M[(w, a)]["sensors"] for a in ok)
    tied = [a for a in ok if M[(w, a)]["sensors"] <= lo + 0.02]
    best = ([a for a in tied if fam[reg](CATALOGUE[a])] or sorted(tied, key=lambda a: M[(w, a)]["sensors"]))[0]
    match = fam[reg](CATALOGUE[best])
    bx.scatter(q_["lambda_s"] / 1e6 + (w.camera_mbps - 14) * 0.02, max(q_["S"] / 1e6, lo_y + 0.6), s=22, marker="o",
               facecolor=LINE if match else "white", edgecolor=LINE, lw=0.9, zorder=4)
bx.set_xlim(0, 7); bx.set_ylim(lo_y, hi_y)
bx.set_xlabel(r"sensor load $\lambda_s$ [Mbit/s]", labelpad=2); bx.set_ylabel(r"spare N6 capacity $S$ [Mbit/s]", labelpad=1)
bx.set_title("(b) Regimes (Prop. 1) vs measured best")
bx.legend([Patch(fc=G_L, ec=OK), Patch(fc=O_L, ec="#d39a52"), Patch(fc=R_L, ec=BAD),
           Line2D([], [], marker="o", ls="", mfc=LINE, mec=LINE, ms=4.5), Line2D([], [], marker="o", ls="", mfc="white", mec=LINE, ms=4.5)],
          ["plenty: reallocate", "contested: head-drop", "infeasible: camera rate\n+ head-drop",
           "best action in regime family", "best action outside it"],
          ncol=2, loc="upper center", bbox_to_anchor=(0.42, -0.25), fontsize=6.2, frameon=False, handlelength=1.3,
          labelspacing=0.3, columnspacing=0.9)

# ---------------------------------------------------------------- (c) conformal safety test on a real observation
cx = fig.add_subplot(gs_bot[0, 0])
wsel = next(w for w in W if w.label() == "cam18_s75_p22")
u = units[(wsel, 1)]; y0 = u["none"]
i0, cand, seg, _ = candidates(wsel, y0, frozen["actions"], pred, p, sh.get((wsel, "none")), Options(top_k=None))
p0 = pred.predict(wsel, "none", y0)
others = [i for i in SERVICES if i != i0]
rows = []
for a in cand:
    pa = pred.predict(wsel, a, y0)
    touched = [i for i in others if affects(CATALOGUE[a], i)]
    harm_hat = max([max(0.0, pa[i] - p0[i]) for i in touched] or [0.0])
    harm_meas = max([u[a].y[i] - y0.y[i] for i in touched] or [0.0])
    J = pred.predicted_cost(pa, a, p, y0.breaches, y0.y["control"]) + p.reconfig_cost * CATALOGUE[a].knobs
    rows.append((a, harm_hat, harm_meas, J))
rows.sort(key=lambda r: r[3])
q, s_, eps = frozen["q"], frozen["scales"]["camera"], p.epsilon["camera"]
for k, (a, hh, hm, J) in enumerate(rows):
    safe = hh + s_ * q <= eps
    cx.barh(k, hh, height=0.56, color=P_HARM, lw=0, zorder=2)
    cx.barh(k, s_ * q, left=hh, height=0.56, color=P_MARG, edgecolor=P_MARG_EC, lw=0.6, zorder=2)
    cx.scatter([max(hm, -0.02)], [k], marker="D", s=16, color=P_MEAS, edgecolor="white", lw=0.5, zorder=4)
    cx.text(0.535, k, "certified" if safe else "rejected", ha="left", va="center", fontsize=6.7, fontweight="bold",
            color=OK if safe else BAD)
    cx.text(0.635, k, rf"$\hat J$ = {J:,.1f}", ha="left", va="center", fontsize=6.7, color=INK)
cx.annotate("selected by TG-CCS (k = 1)", xy=(0.755, 0), xytext=(0.80, 0), ha="left", va="center", fontsize=6.7,
            fontweight="bold", color=SEL, arrowprops=dict(arrowstyle="-|>", color=SEL, lw=0.9, shrinkA=0, shrinkB=0,
            mutation_scale=7))
cx.axvline(eps, color=BAD, lw=1.0, ls=(0, (3, 2)), zorder=3)
cx.text(eps + 0.006, -0.95, rf"tolerance $\epsilon$ = {eps:g}", ha="left", va="bottom", fontsize=6.6, color=BAD)
cx.set_yticks(range(len(rows))); cx.set_yticklabels([NAMES.get(r[0], r[0]) for r in rows]); cx.invert_yaxis()
cx.set_xlim(-0.03, 1.0); cx.set_ylim(len(rows) - 0.4, -1.15)
cx.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5])
cx.spines["bottom"].set_bounds(0, 0.5)
cx.set_xlabel(r"collateral harm to camera / sensors (violation ratio)", labelpad=2)
cx.xaxis.set_label_coords(0.27, -0.14)
cx.set_title(f"(c) Conformal safety test on one measured observation ({wsel.label()}, rep. 1)")
cx.legend([Patch(fc=P_HARM), Patch(fc=P_MARG, ec=P_MARG_EC), Line2D([], [], marker="D", ls="", color=P_MEAS, mec="white", ms=4)],
          ["predicted harm (worst of camera, sensors)", rf"margin $s\hat q$ ($\hat q$ = {q:.2f})", "measured harm"],
          loc="lower right", bbox_to_anchor=(1.0, -0.36), ncol=3, fontsize=6.5, frameon=False, handlelength=1.3,
          columnspacing=1.2)
for a_ in (ax, bx, cx):
    for sp in ("top", "right"):
        a_.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        a_.spines[sp].set_color("#888888")
    a_.tick_params(colors="#444444")
fig.savefig(HERE.parent / "fig_method.pdf", bbox_inches="tight", pad_inches=0.03, metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(HERE.parent / "fig_method.png", dpi=400, bbox_inches="tight", pad_inches=0.03, metadata={"Software": None})
print("wrote fig_method; i0", i0, "gate", seg, "candidates", [(r[0], round(r[1], 3), round(r[2], 3), round(r[3])) for r in rows])

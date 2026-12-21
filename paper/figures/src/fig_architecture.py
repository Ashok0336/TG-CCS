#!/usr/bin/env python3
"""Fig.: overall architecture of TG-CCS on the private 5G prototype, incl. the RAN control path (near-RT RIC,
xApp, E2). Soft palette, orthogonal routing with spaced links. Outputs ../fig_architecture.pdf/.png (no metadata)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle

OUT = Path(__file__).resolve().parent.parent
plt.rcParams.update({"font.family": "DejaVu Sans"})

C = {"factory": "#f2f9ee", "factory_ec": "#8fb87e", "sys": "#fafbfd", "ran": "#eaf2fd", "core": "#f3eefc",
     "n6": "#fff4e6", "n6_ec": "#e9a25a", "edge": "#e8f7f4", "ours": "#fdf1ef", "ours_ec": "#d9706a", "mod": "#ffffff",
     "act": "#d0605a", "line": "#5a5a5a", "box_ec": "#7a7a7a", "obs": "#4a86c5", "tap": "#a77bca",
     "c_ctrl": "#d9706a", "c_cam": "#5f9fd6", "c_sens": "#62b072", "grey": "#4a4a4a", "ink": "#2f2f2f",
     "f_ctrl": "#f6c4c0", "f_cam": "#c3dcf3", "f_sens": "#c8e8ce"}

fig, ax = plt.subplots(figsize=(7.16, 6.3))
ax.set_xlim(0, 100); ax.set_ylim(-1.5, 88.4); ax.axis("off")


def box(x, y, w, h, fc="white", ec=None, lw=1.0, ls="-", r=0.8, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.02,rounding_size={r}", fc=fc,
                                ec=ec or C["box_ec"], lw=lw, ls=ls, zorder=z))


def txt(x, y, s, fs=7.5, bold=False, color=None, ha="center", va="center", ls=1.15, z=6):
    ax.text(x, y, s, fontsize=fs, fontweight="bold" if bold else "normal", color=color or C["ink"], ha=ha, va=va,
            linespacing=ls, zorder=z)


def arrow(p, q, color=None, ls="-", lw=1.1, ms=8, z=4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color or C["line"], lw=lw, ls=ls,
                                 shrinkA=0, shrinkB=0, zorder=z))


def poly(points, color, ls="-", lw=1.2, ms=8, head=True, z=4):
    xs, ys = zip(*points)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt", zorder=z)
    if head:
        arrow(points[-2], points[-1], color=color, lw=lw, ls=ls, ms=ms, z=z)


def tap(x, y):
    ax.add_patch(Circle((x, y), 1.05, fc=C["tap"], ec="white", lw=0.8, zorder=7))
    txt(x, y, "T", fs=5.5, bold=True, color="white", z=8)


def link(x0, x1, y, label, tx):
    """User-plane link with a telemetry tap in the middle; the line stops short of the tap on both sides."""
    ax.plot([x0, tx - 1.3], [y, y], color=C["line"], lw=1.2, zorder=3)
    arrow((tx + 1.3, y), (x1, y), lw=1.2, ms=8)
    tap(tx, y)
    txt(tx, y + 2.6, label, fs=7.0, bold=True)


# ============================== manufacturing cell ==============================
box(1, 69.5, 98, 15, fc=C["factory"], ec=C["factory_ec"], lw=1.0)
txt(2.5, 82.6, "Manufacturing cell (3GPP TS 22.104 services)", fs=8.5, bold=True, ha="left")
devices = [("Robot arm", "motion control, 20 ms cycle\n200 B, survival 1 cycle", C["c_ctrl"], 17),
           ("Camera", "quality inspection\n10 fps, frame deadline 100 ms", C["c_cam"], 50),
           ("Process sensors", "25-75 sensors, 10 Hz\nAoI target 200 ms", C["c_sens"], 83)]
for name, sub, col, cx in devices:
    box(cx - 15, 71, 30, 9.6, ec=col, lw=1.4, z=2)
    txt(cx, 78.3, name, fs=8.8, bold=True, color=col)
    txt(cx, 74.2, sub, fs=6.8, color=C["grey"])

# ============================== UEs ==============================
ues = [("UE1", "SST 2 (URLLC)", C["c_ctrl"], 17), ("UE2", "SST 1 (eMBB)", C["c_cam"], 50), ("UE7", "SST 3 (MIoT)", C["c_sens"], 83)]
for name, sl, col, cx in ues:
    arrow((cx, 71), (cx, 66.8), lw=1.1)
    box(cx - 9, 60.4, 18, 6.2, ec=col, lw=1.2, z=2)
    txt(cx, 64.8, name, fs=8.5, bold=True)
    txt(cx, 62.0, sl, fs=6.6, color=col, bold=True)
    tap(cx + 9, 66.4)

# ============================== 5G system ==============================
box(1, 37.5, 98, 21.5, fc=C["sys"], ec="#a5a5a5", lw=0.8, ls=(0, (4, 2)))
ax.text(33.5, 59.0, " 5G SA network (OAI) ", fontsize=6.8, fontweight="bold", color=C["ink"], ha="center",
        va="center", zorder=6, bbox=dict(fc=C["sys"], ec="none", pad=0.4))
# gNB (radio uplink: UE1 straight down; UE2 and UE7 share one routed path into the gNB)
GX0, GX1 = 3, 21
box(GX0, 40, GX1 - GX0, 13.5, fc=C["ran"], lw=1.1, z=2)
txt(12, 50.4, "gNB (RAN)", fs=9, bold=True)
txt(12, 45.0, "per-slice PRB quota\nproactive UL grant\nE2 agent", fs=6.6, color=C["grey"])
arrow((17, 60.4), (17, 53.7), lw=1.1)                                   # UE1
RB = 56.6                                                              # radio path of UE2 / UE7
ax.plot([50, 50], [60.4, RB], color=C["line"], lw=1.1, zorder=3)
ax.plot([83, 83], [60.4, RB], color=C["line"], lw=1.1, zorder=3)
ax.plot([83, 9], [RB, RB], color=C["line"], lw=1.1, zorder=3)
arrow((9, RB), (9, 53.7), lw=1.1)
txt(66.5, RB + 0.35, "emulated radio uplink", fs=5.8, color=C["grey"], va="bottom")
# UPF, N6 switch, edge, with spaced links and taps
UX0, UX1 = 29, 39
NX0, NX1 = 47, 76
EX0, EX1 = 83, 98
LY = 46.8
link(GX1, UX0, LY, "N3", 25)
box(UX0, 40, UX1 - UX0, 13.5, fc=C["core"], lw=1.1, z=2)
txt((UX0 + UX1) / 2, 48.8, "UPF", fs=9, bold=True); txt((UX0 + UX1) / 2, 44.3, "user-plane\nfunction", fs=6.4, color=C["grey"])
link(UX1, NX0, LY, "N6", 43)
box(NX0, 39.5, NX1 - NX0, 15, fc=C["n6"], ec=C["n6_ec"], lw=1.3, z=2)
txt((NX0 + NX1) / 2, 52.2, "N6 SDN switch (Open vSwitch)", fs=6.5, bold=True)
rows = [("control: strict priority", C["c_ctrl"], C["f_ctrl"], False), ("camera: min / max rate", C["c_cam"], C["f_cam"], False),
        ("sensors: head-drop", C["c_sens"], C["f_sens"], True)]
for j, (lab, col, fcol, hd) in enumerate(rows):
    y = 48.6 - j * 3.6
    for k in range(4):
        stale = hd and k == 3                      # head-drop discards the oldest update, at the head (right)
        x = NX0 + 1.5 + k * 1.5
        ax.add_patch(Rectangle((x, y - 1.1), 1.25, 2.2, fc="white" if stale else fcol, ec=col, lw=0.7, zorder=3))
        if stale:
            ax.plot([x, x + 1.25], [y - 1.1, y + 1.1], color=col, lw=0.7, zorder=4)
    txt(NX0 + 8.0, y, lab, fs=6.1, bold=True, color=col, ha="left")
link(NX1, EX0, LY, "", 79.5)
box(EX0, 40, EX1 - EX0, 13.5, fc=C["edge"], lw=1.1, z=2)
txt((EX0 + EX1) / 2, 50.0, "Edge server", fs=8.0, bold=True)
txt((EX0 + EX1) / 2, 45.0, "robot control\ninspection\nmonitoring", fs=6.6, color=C["grey"])

# ============================== control plane: RIC and ONOS ==============================
RY0, RY1 = 25.0, 32.8
box(2.5, RY0, 20, RY1 - RY0, fc=C["ran"], lw=1.1, z=2)
txt(12.5, 30.4, "near-RT RIC + xApp", fs=6.9, bold=True); txt(12.5, 27.1, "FlexRIC: slice control, KPM", fs=5.9, color=C["grey"])
arrow((5, RY1), (5, 40), color=C["act"], lw=1.4, ms=9)                                      # E2 control
txt(6.0, 36.4, "E2 control", fs=5.9, bold=True, color=C["act"], ha="left")
arrow((20.5, 40), (20.5, RY1), color=C["obs"], ls=(0, (3, 2)), lw=1.2, ms=8)                # E2SM-KPM
txt(19.6, 34.3, "E2SM-KPM", fs=5.9, bold=True, color=C["obs"], ha="right")
OX0, OX1 = 51, 72
box(OX0, RY0, OX1 - OX0, RY1 - RY0, lw=1.1, z=2)
txt((OX0 + OX1) / 2, 30.4, "ONOS (SDN)", fs=8, bold=True); txt((OX0 + OX1) / 2, 27.1, "OpenFlow, OVSDB, tc", fs=6.4, color=C["grey"])
arrow((61.5, RY1), (61.5, 39.5), color=C["act"], lw=1.4, ms=9)
txt(62.6, 36.4, "rates, head-drop", fs=6.0, bold=True, color=C["act"], ha="left")

# ============================== TG-CCS ==============================
box(1, 1.5, 98, 19.5, fc=C["ours"], ec=C["ours_ec"], lw=1.3)
txt(57.0, 19.2, "Edge controller: TG-CCS (this work)", fs=8.4, bold=True, color=C["act"])
mods = [("1 Observe", "segment delays\nUE / N3 / N6 / edge\n+ per-slice KPM"),
        ("2 Telemetry gate", "where is the delay?\nwhich domain can\nremove it?"),
        ("3 Predict & certify", "effect on every service\n+ conformal bound on\ncollateral harm"),
        ("4 Select and act", "lowest production cost:\nRAN / N6 / camera\nor no action")]
xs = [3.5, 27.5, 51.5, 75.5]
for (t, s), x in zip(mods, xs):
    box(x, 4.2, 21, 12.3, fc=C["mod"], ec=C["ours_ec"], lw=0.9, z=2)
    txt(x + 10.5, 13.8, t, fs=7.3, bold=True)
    txt(x + 10.5, 8.2, s, fs=6.6, color=C["grey"])
for x in xs[:-1]:
    arrow((x + 21.3, 10.3), (x + 23.7, 10.3), color=C["act"], lw=1.1, ms=8)
poly([(86, 4.2), (86, 2.4), (14, 2.4), (14, 4.2)], C["act"], lw=0.9, ms=6)
ax.text(50, 2.4, " verify in the next window ", fontsize=6.0, color=C["act"], ha="center", va="center", zorder=7,
        bbox=dict(fc=C["ours"], ec="none", pad=0.1))

# observation (blue dashed): taps + KPM -> Observe
OBS = dict(color=C["obs"], ls=(0, (3, 2)), lw=1.0)
bus = 34.6
for x in (25, 43, 79.5):
    ax.plot([x, x], [45.7, bus], zorder=3, **OBS)
ax.plot([25, 79.5], [bus, bus], zorder=3, **OBS)        # UE taps feed the same stream (see legend / module 1)
poly([(25, bus), (25, 18.4), (21, 18.4), (21, 16.5)], C["obs"], ls=(0, (3, 2)), lw=1.0, ms=7)
poly([(12.5, RY0), (12.5, 16.5)], C["obs"], ls=(0, (3, 2)), lw=1.0, ms=7)      # KPM via the xApp

# corrective actions (red): one action bus from "Select and act"
abus = 23
poly([(88, 16.5), (88, abus)], C["act"], lw=1.3, head=False)
ax.plot([8, 99.3], [abus, abus], color=C["act"], lw=1.3, zorder=4)
arrow((8, abus), (8, RY0), color=C["act"], lw=1.3, ms=9)                        # -> RIC
arrow((61.5, abus), (61.5, RY0), color=C["act"], lw=1.3, ms=9)                  # -> ONOS
poly([(99.3, abus), (99.3, 85.8), (60, 85.8), (60, 80.6)], C["act"], lw=1.3, ms=9)  # -> camera
txt(79.5, 87.2, "application action: camera rate", fs=6.4, bold=True, color=C["act"], z=7)

# legend
ly = -0.4
items = [("user-plane traffic", dict(color=C["line"], lw=1.2)), ("observation", dict(color=C["obs"], lw=1.1, ls=(0, (3, 2)))),
         ("corrective action", dict(color=C["act"], lw=1.3))]
x = 3
for lab, kw in items:
    ax.plot([x, x + 4], [ly, ly], **kw); txt(x + 5, ly, lab, fs=6.8, ha="left"); x += 22
ax.add_patch(Circle((x + 1.5, ly), 1.0, fc=C["tap"], ec="white", lw=0.6)); txt(x + 3.5, ly, "telemetry tap (timestamp)", fs=6.8, ha="left")

# no metadata (creator, producer, dates, software) in the output files
fig.savefig(OUT / "fig_architecture.pdf", bbox_inches="tight", pad_inches=0.03,
            metadata={"Creator": None, "Producer": None, "CreationDate": None})
fig.savefig(OUT / "fig_architecture.png", dpi=400, bbox_inches="tight", pad_inches=0.03, metadata={"Software": None})
print("wrote", OUT / "fig_architecture.pdf")

"""Figure 2: the paired audit protocol. Usage: python plot_protocol.py OUTPUT_PREFIX"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

W, H = 1924, 1780  # pixels at 240 dpi
DARK, TEXT, ARROW = "#17384B", "#263238", "#546A73"
STEPS = [
    (141, 327, "1  Freeze the evaluation question", "Pinned traces, case labels, key catalog, scoring horizon, phase and practical margin"),
    (358, 561, "2  Verify paired acquisition support",
     "Match complete-block key opportunities; record finite observations, per-bin peak,\nsource availability, deadlines and physical grouping separately"),
    (592, 850, "3  Cross initialization controls within each fixed policy",
     "Canonical carry + zero; carry with missing prefix; observed-only (if supported);\nlegal pre-roll on identical scored window. For calibration isolation, use a common\n"
     "eligible catalog and fixed actual post observations; report candidate attrition."),
    (881, 1105, "4  Run supported rankers and retain all outcomes",
     "Report paired gains/losses, ranks, failures, empty results and group uncertainty;\nstate unsupported missing-value inputs explicitly. Do not substitute fallback ranks."),
    (1140, 1353, "5  Evaluate prespecified decision gate",
     "Do support checks pass, and do paired uncertainty intervals clear the\npredefined practical margin in the same direction across required controls?"),
]
EXITS = [
    (102, 958, "YES: consistent advantage", "Report a CONDITIONAL ADVANTAGE only for\nthe tested methods, cases and controls.\nIndependently validate physical cost.", "#E8F3EC", "#3A7D57"),
    (966, 1822, "NO / INCOMPLETE: qualify",
     "Report UNSUPPORTED, INCONCLUSIVE,\nREPRESENTATION-CONDITIONED or\nNO PRACTICAL DIFFERENCE. Do not select\na universally superior policy.", "#FFF1E6", "#B06A2C"),
]

plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
fig = plt.figure(figsize=(W / 240, H / 240), dpi=240)
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, W), ylim=(H, 0))
ax.axis("off")


def box(left, right, top, bottom, title, body, fill, edge):
    ax.add_patch(FancyBboxPatch((left, top), right - left, bottom - top, boxstyle="round,pad=0,rounding_size=16", fc=fill, ec=edge, lw=1.1))
    x = (left + right) / 2
    ax.text(x, top + 57, title, ha="center", va="center", fontsize=11, fontweight="bold", color=DARK)
    ax.text(x, top + 88, body, ha="center", va="top", fontsize=9.4, color=TEXT, linespacing=1.2)


def arrow(start, end):
    ax.annotate("", end, start, arrowprops=dict(arrowstyle="-|>", color=ARROW, lw=1.1, shrinkA=0, shrinkB=0, mutation_scale=9))


ax.text(W / 2, 62, "Paired audit for telemetry-policy evaluation", ha="center", va="center", fontsize=15.5, fontweight="bold", color=DARK)
for n, (top, bottom, title, body) in enumerate(STEPS):
    box(102, 1822, top, bottom, title, body, "#EFF4FB", "#2C5F85")
    if n:
        arrow((W / 2, STEPS[n - 1][1]), (W / 2, top))
for left, right, title, body, fill, edge in EXITS:
    box(left, right, 1453, 1712, title, body, fill, edge)
    arrow((W / 2, STEPS[-1][1]), ((left + right) / 2, 1453))
for extension in ("pdf", "png"):
    fig.savefig(f"{sys.argv[1]}.{extension}", dpi=240)

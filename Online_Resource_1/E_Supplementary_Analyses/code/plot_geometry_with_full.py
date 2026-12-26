"""Figure 5 with full acquisition as baseline. Usage: python plot_geometry_with_full.py input_geometry.csv OUT_PREFIX"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

d = pd.read_csv(sys.argv[1])
d = d[(d.suite == "re2") & d.fault.isin(["disk", "socket"])]
d["deficient"] = d["rank"] < d["columns"]
STYLE = [("full", "#7a7a7a", "Full acquisition"), ("rr16", "#266c9d", "RR16"), ("burst16p1", "#d07b2c", "Burst phase 1")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.823), gridspec_kw={"width_ratios": [1.15, 1]})
x, w = np.arange(3), 0.26
for i, (policy, color, label) in enumerate(STYLE):
    p = d[d.policy == policy]
    counts = p.groupby("system").deficient.sum().reindex(["ob", "ss", "tt"])
    assert (p.groupby("system").size() == 30).all()
    ax[0].bar_label(ax[0].bar(x + (i - 1) * w, counts, w, color=color, label=label), fmt="%d", padding=2, fontsize=9)
    lo, hi = p.distinct_rows.min(), p.distinct_rows.max()
    ax[1].plot([lo, hi], [i, i], "-o", lw=4, color=color, markersize=7)
    ax[1].text(min(max((lo + hi) / 2, 130), 1330), i - 0.22, f"{lo:,}–{hi:,}", ha="center", color=color, fontweight="bold",
               bbox=dict(facecolor="white", edgecolor="none", pad=0.5), zorder=5)
ax[0].set(ylim=(0, 35), xticks=x, xticklabels=["Online\nBoutique", "Sock\nShop", "Train\nTicket"], ylabel="Numerically rank-deficient\ncases of 30")
ax[0].set_title("A  Correlation rank deficiency", loc="left", fontweight="bold")
ax[1].set(xlim=(0, 1560), yticks=range(3), yticklabels=[s[2] for s in STYLE], ylim=(2.5, -0.6), xlabel="Distinct row vectors (of 1,440)")
ax[1].axvline(1440, ls="--", color="gray", lw=0.8)
ax[1].set_title("B  Distinct rows after carry", loc="left", fontweight="bold")
fig.legend(*ax[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False, fontsize=9)
fig.subplots_adjust(left=0.09, right=0.97, top=0.82, bottom=0.17, wspace=0.5)
for ext in ("pdf", "png"):
    fig.savefig(f"{sys.argv[2]}.{ext}", dpi=240)

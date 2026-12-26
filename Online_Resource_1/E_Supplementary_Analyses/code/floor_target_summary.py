"""Summaries for parts B4 and B5. Usage: python floor_target_summary.py floor_and_target.csv"""
import sys

import pandas as pd

from common import KEY, simulated_limits

d = pd.read_csv(sys.argv[1])
assert d.stagger_rank.notna().all() and d.burst_rank.notna().all()
d["s"], d["b"] = (d.stagger_rank == 1).astype(int), (d.burst_rank == 1).astype(int)
d["gap"] = d.s - d.b
rows = []
for group, keep in {"RE2": d.suite == "re2", "RE1": d.suite == "re1", "RE2 tt": (d.suite == "re2") & (d.system == "tt"),
                    "RE1 tt": (d.suite == "re1") & (d.system == "tt"), "RE2 without tt": (d.suite == "re2") & (d.system != "tt"),
                    "RE1 without tt": (d.suite == "re1") & (d.system != "tt")}.items():
    for (unit, floor, cal), x in d[keep].groupby(["unit", "floor", "calibration"]):
        n, by = x.case.nunique(), x.groupby("phase")[["s", "b", "gap"]].sum()
        lo, hi = simulated_limits(x.groupby(KEY).gap.sum()) / 16 / n * 100
        rows.append(dict(group=group, unit=unit, floor=floor, calibration=cal, n=n, stagger_mean=by.s.mean(), burst_mean=by.b.mean(), gap_mean=by.gap.mean(),
                         gap_pp=100 * by.gap.mean() / n, lo_pp=lo, hi_pp=hi, gap_min=by.gap.min(), gap_max=by.gap.max(),
                         peak_max=x.peak_keys.max(), peak_median=x.groupby("case").peak_keys.max().median(), burst_peak_max=x.burst_peak.max()))
out = pd.DataFrame(rows)
out.to_csv(sys.argv[1].replace(".csv", "_summary.csv"), index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(out.round(2).to_string())

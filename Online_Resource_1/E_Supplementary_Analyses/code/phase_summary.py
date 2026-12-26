"""Summaries for parts B1 and B2. Usage: python phase_summary.py phase_calibration.csv"""
import sys

import pandas as pd

from common import KEY, exact_limits, simulated_limits

d = pd.read_csv(sys.argv[1])
d["s"], d["b"] = (d.stagger_rank == 1).astype(int), (d.burst_rank == 1).astype(int)
d["gap"] = d.s - d.b
assert d.stagger_rank.notna().all() and d.burst_rank.notna().all()
groups = {"RE2": d.suite == "re2", "RE2 disk/socket": d.fault.isin(["disk", "socket"]) & (d.suite == "re2"),
          "RE2 cpu/delay": d.fault.isin(["cpu", "delay"]) & (d.suite == "re2"), "RE1": d.suite == "re1"}
groups |= {f"{s.upper()} {y}": (d.suite == s) & (d.system == y) for s in ("re2", "re1") for y in ("ob", "ss", "tt")}
groups |= {f"{s.upper()} without tt": (d.suite == s) & (d.system != "tt") for s in ("re2", "re1")}
rows = []
for comparison in ("matched", "reference"):
    for name, keep in groups.items():
        for cal in ("canonical", "nozero", "oracle", "oracle_mean", "oracle_scale"):
            x = d[keep & (d.comparison == comparison) & (d.calibration == cal)]
            n, by = x.case.nunique(), x.groupby("phase")[["s", "b", "gap"]].sum()
            per_case = x.groupby(KEY).gap.sum()  # summed over 16 phases, so integer
            lo, hi = simulated_limits(per_case) / 16 / n * 100
            wins = x.groupby("phase").apply(lambda g: pd.Series({"s_only": (g.gap > 0).sum(), "b_only": (g.gap < 0).sum()}), include_groups=False)
            rows.append(dict(comparison=comparison, group=name, calibration=cal, n=n, stagger_mean=by.s.mean(), burst_mean=by.b.mean(),
                             gap_mean=by.gap.mean(), gap_pp=100 * by.gap.mean() / n, lo_pp=lo, hi_pp=hi, gap_min=by.gap.min(), gap_max=by.gap.max(),
                             phases_burst_better=(by.gap < 0).sum(), phases_equal=(by.gap == 0).sum(),
                             stagger_only=wins.s_only.mean(), burst_only=wins.b_only.mean(),
                             equal_rank=(x.stagger_rank == x.burst_rank).groupby(x.phase).sum().mean()))
            if cal != "canonical":
                base = d[keep & (d.comparison == comparison) & (d.calibration == "canonical")].groupby(KEY).gap.sum()
                lo, hi = simulated_limits(base - per_case) / 16 / n * 100
                rows[-1] |= dict(interaction_pp=100 * (base - per_case).sum() / 16 / n, i_lo=lo, i_hi=hi)
out = pd.DataFrame(rows)
out.to_csv(sys.argv[1].replace(".csv", "_summary.csv"), index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(out.round(2).to_string())
    x = d[(d.comparison == "matched") & (d.phase == 1)]

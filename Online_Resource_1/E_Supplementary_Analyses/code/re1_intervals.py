"""Section 6.1: RE1 contrasts and exact grouped-resampling limits from the reconstructed per-case table.

Usage: python re1_intervals.py re1.csv
"""
import sys

import pandas as pd

from common import KEY, exact_limits

d = pd.read_csv(sys.argv[1])
d = d[(d.method == "nsigma") & d.variant.str.startswith("fixed_actual")]
for horizon in ("full", "short60"):
    for other in ("burst16p1", "burst16p8"):
        gap = {}
        for mode in ("canonical", "nozero"):
            x = d[(d.horizon == horizon) & (d.variant == "fixed_actual_" + mode)]
            a, b = (x[x.policy == p].set_index(KEY)["rank"].sort_index() for p in ("rr16", other))
            hit_a, hit_b = (a == 1).astype(int), (b == 1).astype(int)
            gap[mode] = hit_a - hit_b
            by = gap[mode].groupby("system").sum().to_dict()
            print(f"{horizon} rr16 vs {other} {mode}: {hit_a.sum()} vs {hit_b.sum()}, exclusive {(gap[mode] > 0).sum()} vs {(gap[mode] < 0).sum()}, "
                  f"equal ranks {(a == b).sum()}, by system {by}")
        for name, g in (("canonical", gap["canonical"]), ("nozero", gap["nozero"]), ("interaction", gap["canonical"] - gap["nozero"])):
            lo, hi = exact_limits(g)
            print(f"   {name}: {g.sum():+d}/375 = {100 * g.mean():+.2f} pp, exact 95% limits [{100 * lo / 375:+.2f}, {100 * hi / 375:+.2f}]")
        i = gap["canonical"] - gap["nozero"]
        no_tt = i[i.index.get_level_values("system") != "tt"]
        print(f"   interaction without TrainTicket {100 * no_tt.mean():+.2f} pp;",
              "leave-one-fault-out", {f: int(i.sum() - v) for f, v in i.groupby("fault").sum().items()},
              "leave-one-group-out range", (i.sum() - i.groupby(["system", "fault", "service"]).sum()).agg(["min", "max"]).tolist())

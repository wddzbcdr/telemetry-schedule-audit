"""Compare the reconstructed controls with the archived aggregate tables in Online Resource 1, cell by cell.

Usage: python compare_archives.py RESULT_FOLDER ONLINE_RESOURCE_FOLDER OUT.csv
"""
import sys
from pathlib import Path

import pandas as pd

res, archive = Path(sys.argv[1]), Path(sys.argv[2])
table = lambda name: pd.read_csv(next(archive.glob(f"*/{name}")))
cohort = lambda d: d.fault.isin(["cpu", "delay"]).map({True: "cpu_delay", False: "disk_socket"})
out = []


def check(name, new, old, keys, columns):
    """columns: {new column: (archived column, tolerance)}"""
    m = new.merge(old, on=keys, suffixes=("_new", "_old"))
    assert len(m), name
    for a, (b, tol) in columns.items():
        x = m[a + "_new"] if a + "_new" in m else m[a]
        y = m[b + "_old"] if b + "_old" in m else m[b]
        bad = (x - y).abs() > tol
        out.append(dict(control=name, quantity=a, cells=len(m), mismatches=int(bad.sum()), largest_difference=float((x - y).abs().max())))
        if bad.any():
            print(name, a, "\n", m[bad][keys].assign(new=x[bad], old=y[bad]).head(12).to_string())


def counts(d, keys):
    d = d.assign(hit=(d["rank"] == 1), hit_all=d.unrestricted_rank == 1, rr=(1 / d["rank"]).fillna(0), rr_all=(1 / d.unrestricted_rank).fillna(0))
    return d.groupby(keys).agg(top1=("hit", "sum"), top1_all=("hit_all", "sum"), mrr=("rr", "mean"), mrr_all=("rr_all", "mean"), size=("catalog", "mean"),
                               size_sum=("catalog", "sum"), absent=("rank", lambda r: r.isna().sum())).reset_index()


# Section 5.4.2
d = pd.read_csv(res / "prehistory.csv").assign(scope=lambda x: cohort(x))
d[["state", "mode"]] = d.variant.str.split("_", expand=True)
d["mode"] = d["mode"].replace("nozero", "carry_nozero")
new = counts(pd.concat([d, d.assign(scope="all")]), ["scope", "policy", "horizon", "state", "mode"])
old = table("S39_summary.csv")
check("prehistory, common catalog", new, old[old.eligibility == "all_common_"], ["scope", "policy", "horizon", "state", "mode"],
      dict(top1=("AC1", 0), mrr=("MRR", 1e-9), size=("mean_eligible", 1e-9)))
check("prehistory, unrestricted", new, old[old.eligibility == "unrestricted"], ["scope", "policy", "horizon", "state", "mode"],
      dict(top1_all=("AC1", 0), mrr_all=("MRR", 1e-9)))

# Section 5.4.3
d = pd.read_csv(res / "backfill.csv").assign(scope=lambda x: cohort(x))
new = counts(pd.concat([d, d.assign(scope="all")]), ["scope", "policy", "horizon", "variant"])
old = table("S40_summary.csv")
print("backfill modes", old["mode"].unique(), old.eligibility.unique())
names = {m: ("canonical" if m == "canonical" else "card_cropped" if "crop" in m or "prefix" in m else "card") for m in old["mode"].unique()}
old = old.assign(variant=old["mode"].map(names))
check("backfill, common catalog", new, old[old.eligibility == "all_common_"], ["scope", "policy", "horizon", "variant"], dict(top1=("AC1", 0), mrr=("MRR", 1e-9)))
check("backfill, unrestricted", new, old[old.eligibility == "unrestricted"], ["scope", "policy", "horizon", "variant"], dict(top1_all=("AC1", 0), mrr_all=("MRR", 1e-9)))

# Section 7.3
d = pd.read_csv(res / "marker.csv")
d[["offset", "mode"]] = d.variant.str.split("|", expand=True)
d["offset"], d["cohort"] = d.offset.astype(int), cohort(d)
print("marker scopes", table("S43_marker_sensitivity_summary.csv").scope.unique())
for grid, file in (("large", "S43_marker_sensitivity_summary.csv"), ("small", "S43_marker_small_offsets_summary.csv")):
    old = table(file)
    old["scope"] = old.scope.map(lambda s: s if s == "fixed_actual_post" else "shifted_window")
    new = counts(d[d.grid == grid], ["cohort", "policy", "horizon", "scope", "offset", "mode"])
    check(f"marker, {grid} grid", new, old, ["cohort", "policy", "horizon", "scope", "offset", "mode"],
          dict(top1=("all_common_top1", 0), size_sum=("all_common_eligible", 0), absent=("all_common_root_absent", 0), top1_all=("top1", 0)))

# Section 5.4.4
d = pd.read_csv(res / "origin.csv").assign(cohort=lambda x: cohort(x))
f = lambda a, b: ((d[a] == 1) != (d[b] == 1)).astype(int)
d["changed"], d["changed_unguarded"] = f("rank", "base_rank"), f("unguarded_rank", "unguarded_base_rank")
d["rank_changed"], d["rank_changed_unguarded"] = (d["rank"] != d.base_rank).astype(int), (d.unguarded_rank != d.unguarded_base_rank).astype(int)
sampled = d[d.policy != "full"].groupby(["transform", "variant"])[["changed", "changed_unguarded", "rank_changed", "rank_changed_unguarded"]].sum()
print(sampled.to_string(), "\nsampled records", len(d[(d.policy != "full") & (d["transform"] == "add") & (d.variant == "canonical")]))
old = table("S42_summary.csv")
print("origin labels", old["transform"].unique(), old["mode"].unique())
t = {x: ("add" if x in ("plus", "add", "shift_plus", "add_offset") else "subtract" if x in ("minus", "subtract", "shift_minus", "subtract_offset") else x) for x in old["transform"].unique()}
v = {x: ("sentinel" if "sentinel" in x else x) for x in old["mode"].unique()}
old = old.assign(transform=old["transform"].map(t), variant=old["mode"].map(v))
new = d.assign(hit=d["rank"] == 1).groupby(["cohort", "policy", "horizon", "transform", "variant"]).agg(top1=("hit", "sum"), changed=("changed", "sum")).reset_index()
check("numerical origin", new, old, ["cohort", "policy", "horizon", "transform", "variant"], dict(top1=("fixed_top1", 0), changed=("fixed_top1_changed", 0)))

# Section 6.1
d = pd.read_csv(res / "re1.csv").rename(columns={"variant": "mode"})
new = counts(d, ["horizon", "method", "mode", "policy"])
keys = ["horizon", "method", "mode", "policy"]
check("RE1, common catalog", new, table("S44_grand_common_summary.csv"), keys, dict(top1=("top1", 0), mrr=("mrr", 1e-9), size_sum=("common_keys", 0)))
check("RE1, unrestricted", new, table("S44_summary.csv"), keys, dict(top1_all=("top1", 0)))

pd.DataFrame(out).to_csv(sys.argv[3], index=False)
print(pd.DataFrame(out).to_string())

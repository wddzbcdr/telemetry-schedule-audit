"""Part F4: metric-only EASE on masked RE2 metrics. The authors' `ease` function is called unchanged.

Usage: python ease_adapter.py OUT.csv EASE_RCA_CLONE ARCHIVED_RANKS.csv RE2_FOLDER [RE2_FOLDER ...]
EASE_RCA_CLONE: github.com/ss2lyf/EASE-RCA at de07ed3a1bea226937088b8041aa6c7af5730c94.
ARCHIVED_RANKS.csv: S33_ease_derived_rank_audit.csv in folder D.
"""
import importlib.util
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from common import Case, burst, stagger


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run(job):
    clone, folder = job
    source = Path(clone) / "RCAEval/RCAEval"
    # ease.py needs only drop_constant from this one module, so the package's optional imports are not loaded.
    load("RCAEval.io.time_series", source / "io/time_series.py")
    ease = load("ease_authors", source / "e2e/ease.py").ease
    case = Case(folder)
    frame = pd.read_parquet(Path(folder) / "metrics.parquet").set_index("time")
    start = int(frame.index.min())
    frame = frame.reindex(range(start, start + case.n)).replace([np.inf, -np.inf], np.nan)
    frame.index.name = "time"
    inject = start + case.inject
    kept = [c for c in frame.columns if c != "time.1" and not c.endswith("_latency-50")]
    masks = dict(full=np.ones(frame.shape, bool), rr16=stagger(case), burst16p1=burst(case, 1), burst16p8=burst(case, 8))
    rows = []
    for policy, mask in masks.items():
        data = frame.where(mask)[kept].ffill().fillna(0).rename(columns=lambda c: c.replace("_latency-90", "_latency")).reset_index()
        before, after = data[data["time"] < inject].tail(600), data[data["time"] >= inject]
        for horizon, length in (("full600", 600), ("short60", 60)):
            metric = pd.concat([before, after.head(length)], ignore_index=True)
            services = [x.rsplit("_", 1)[0].replace("-db", "") for x in ease({"metric": metric}, inject_time=inject)["ranks"]]
            services = list(dict.fromkeys(services))
            rows.append(dict(case=case.name, system=case.system, horizon=horizon, policy=policy,
                             rank=services.index(case.root) + 1 if case.root in services else None))
    return rows


if __name__ == "__main__":
    out, clone, archive = sys.argv[1:4]
    old = pd.read_csv(archive)
    folders = {p.name: p for root in sys.argv[4:] for p in Path(root).glob("re2*_*")}
    with ProcessPoolExecutor(2) as pool:
        new = pd.DataFrame([r for part in pool.map(run, [(clone, folders[c]) for c in old["case"].unique()]) for r in part])
    both = old.merge(new, on=["case", "horizon", "policy"], suffixes=("_archived", ""), validate="1:1", how="outer")
    both["match"] = both["rank_archived"].fillna(0) == both["rank"].fillna(0)
    both[["cohort", "case", "system", "horizon", "policy", "rank_archived", "rank", "match"]].to_csv(out, index=False)
    print(len(both), "ranks,", int((~both["match"]).sum()), "mismatches")
    both["top1"], both["rr"] = both["rank"] == 1, (1 / both["rank"]).fillna(0)
    print(both.groupby(["cohort", "horizon", "policy"]).agg(n=("top1", "size"), top1=("top1", "sum"), mrr=("rr", "mean")).round(4).to_string())

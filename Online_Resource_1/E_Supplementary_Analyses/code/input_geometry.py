"""Part B3: rank of the correlation matrix with a full-acquisition control.

Usage: python input_geometry.py OUT.csv CASE_FOLDER [CASE_FOLDER ...]
Complete 16-step blocks over the whole trace, forward fill then zero, time and constant columns removed.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from common import Case, burst, ffill, stagger, zero


def run(folder):
    case = Case(folder)
    stop = case.n // 16 * 16
    schedules = dict(full=np.ones((case.n, len(case.keys)), bool), rr16=stagger(case), burst16p1=burst(case, 1))
    rows = []
    for policy, mask in schedules.items():
        x = zero(ffill(case.observed(mask)[:stop]))
        x = x[:, (x != x[0]).any(0)]
        singular = np.linalg.svd(np.corrcoef(x, rowvar=False), compute_uv=False)
        distinct = len(np.unique(x, axis=0))
        d = x.shape[1]
        rows.append(dict(case=case.name, **case.key(), policy=policy, rows=stop, columns=d, distinct_rows=distinct,
                         bound=min(stop - 1, distinct - 1, d),
                         rank=int((singular > singular.max() * d * np.finfo(float).eps).sum()),
                         rank_tol_1e10=int((singular > singular.max() * 1e-10).sum())))
    return rows


if __name__ == "__main__":
    folders = [f for root in sys.argv[2:] for f in sorted(Path(root).glob("re2*_*")) if (f / "metrics.parquet").exists()]
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(run, folders) for r in part]
    pd.DataFrame(rows).to_csv(sys.argv[1], index=False)
    print(len(folders), "cases", len(rows), "rows")

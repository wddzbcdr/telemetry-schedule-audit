"""Parts B4 and B5: uniform scale floor and target-level stagger, on the 16 matched phases.

Usage: python floor_and_target.py OUT.csv CASE_FOLDER [CASE_FOLDER ...]
"""
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from common import Case, burst, ffill, fit, root_rank, service, stagger, zero
from phase_calibration import prepare

FLOORS = (0, 0.01, 0.03, 0.1, 0.3, 1)


def target_stagger(case, by_block, rotation):
    """by_block: the burst mask at phase 0, which holds each block's selected keys on the block's first step."""
    offset = np.array([(int(hashlib.sha256(service(c).encode()).hexdigest(), 16) + rotation) % 16 for c in case.keys])
    mask = np.zeros_like(by_block)
    for start in range(0, case.n, 16):
        keys = np.flatnonzero(by_block[start])
        t = start + offset[keys]
        mask[t[t < case.n], keys[t < case.n]] = True
    return mask


def run(folder):
    case = Case(folder)
    stop, k = case.n // 16 * 16, len(case.keys)
    oracle = fit(zero(ffill(case.observed(np.ones((case.n, k), bool))[:case.inject])))
    phase0, rows = burst(case, 0), []
    count = lambda m: m[:stop].reshape(-1, 16, k).sum(1)
    for r in range(16):
        masks = dict(key=stagger(case, r), target=target_stagger(case, phase0, r), burst=burst(case, r))
        assert (count(masks["key"]) == count(masks["target"])).all() and (count(masks["key"]) == count(masks["burst"])).all()
        arms = {a: prepare(case, m, stop, oracle) for a, m in masks.items()}
        for unit in ("key", "target"):
            catalog = arms[unit][0] & arms["burst"][0]
            for calibration in ("canonical", "nozero", "oracle"):
                for f in FLOORS if unit == "key" else (0,):
                    ranks = {}
                    for arm in (unit, "burst"):
                        _, top, fits = arms[arm]
                        centre, scale = fits[calibration]
                        ranks[arm] = root_rank(case, (top - centre) / np.maximum(scale, f * np.abs(centre)), catalog)
                    rows.append(dict(case=case.name, **case.key(), unit=unit, phase=r, calibration=calibration, floor=f,
                                     peak_keys=int(masks[unit][:stop].sum(1).max()), burst_peak=int(masks["burst"][:stop].sum(1).max()),
                                     services=len({service(c) for c in case.keys}), stagger_rank=ranks[unit], burst_rank=ranks["burst"]))
    return rows


if __name__ == "__main__":
    folders = [f for root in sys.argv[2:] for f in sorted(Path(root).glob("re[12]*_*")) if (f / "metrics.parquet").exists()]
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(run, folders) for r in part]
    pd.DataFrame(rows).to_csv(sys.argv[1], index=False)
    print(len(folders), "cases", len(rows), "rows")

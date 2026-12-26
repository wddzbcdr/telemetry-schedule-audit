"""Parts B1 and B2: calibration replacement at all 16 matched phases.

Usage: python phase_calibration.py OUT.csv CASE_FOLDER [CASE_FOLDER ...]   (folders that contain re1*/re2* case folders)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from common import Case, burst, ffill, fit, post_max, root_rank, stagger, zero

CALIBRATIONS = ["canonical", "nozero", "oracle", "oracle_mean", "oracle_scale"]


def prepare(case, mask, stop, oracle):
    obs = case.observed(mask)[:stop]
    held = ffill(obs[:case.inject])
    ok_c, mean_c, sd_c = fit(zero(held))
    ok_n, mean_n, sd_n = fit(held)
    ok_o, mean_o, sd_o = oracle
    ok_p, top = post_max(obs[case.inject:])
    fits = dict(canonical=(mean_c, sd_c), nozero=(mean_n, sd_n), oracle=(mean_o, sd_o),
                oracle_mean=(mean_o, sd_c), oracle_scale=(mean_c, sd_o))
    return ok_c & ok_n & ok_o & ok_p, top, fits


def run(folder):
    case = Case(folder)
    stop = case.n // 16 * 16
    full = np.ones((case.n, len(case.keys)), bool)
    oracle = fit(zero(ffill(case.observed(full)[:case.inject])))
    arms = {}
    for r in range(16):
        s, b = stagger(case, r), burst(case, r)
        assert (s[:stop].reshape(-1, 16, len(case.keys)).sum(1) == b[:stop].reshape(-1, 16, len(case.keys)).sum(1)).all()
        arms["stagger", r], arms["burst", r] = prepare(case, s, stop, oracle), prepare(case, b, stop, oracle)
    rows = []
    for comparison in ("matched", "reference"):
        for r in range(16):
            pair = {"stagger": arms["stagger", r if comparison == "matched" else 0], "burst": arms["burst", r]}
            catalog = pair["stagger"][0] & pair["burst"][0]
            for calibration in CALIBRATIONS:
                ranks = {}
                for arm, (_, top, fits) in pair.items():
                    centre, scale = fits[calibration]
                    ranks[arm] = root_rank(case, (top - centre) / scale, catalog)
                rows.append(dict(case=case.name, **case.key(), comparison=comparison, phase=r, calibration=calibration,
                                 catalog=int(catalog.sum()), stagger_rank=ranks["stagger"], burst_rank=ranks["burst"]))
    return rows


if __name__ == "__main__":
    folders = [f for root in sys.argv[2:] for f in sorted(Path(root).glob("re[12]*_*")) if (f / "metrics.parquet").exists()]
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(run, folders) for r in part]
    pd.DataFrame(rows).to_csv(sys.argv[1], index=False)
    print(len(folders), "cases", len(rows), "rows")

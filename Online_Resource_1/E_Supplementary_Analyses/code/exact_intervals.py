"""Exact grouped-resampling limits for the paired AC@1 contrasts and post hoc interactions.

Usage: python exact_intervals.py primary_raw_to_table_source_and_recipes.zip
The input zip is in folder A of Online Resource 1. Needs numpy and pandas.
Within each system-by-fault stratum, target-service groups are drawn with replacement, as many as
the stratum holds, with all repetitions kept together. The distribution of the summed paired
difference is enumerated by convolution, so the limits do not depend on a seed.
"""
import collections
import io
import sys
import zipfile
from fractions import Fraction

import numpy as np
import pandas as pd

archive = zipfile.ZipFile(sys.argv[1])
KEY = ["system", "fault", "root_cause_service", "rep"]


def load(stage):
    return pd.read_csv(io.BytesIO(archive.read(f"offline/{stage}/case_results.csv")))


def gap(rows, a, b, horizon="full", mode=None):
    """Case-level top-1 difference, policy a minus policy b, N-sigma."""
    rows = rows[rows.horizon == horizon]
    if "method" in rows:
        rows = rows[rows.method == "nsigma"]
    if mode is not None:
        rows = rows[rows["mode"] == mode]
    hit = {p: rows[rows.policy == p].set_index(KEY).top1.astype(int) for p in (a, b)}
    assert hit[a].index.is_unique and set(hit[a].index) == set(hit[b].index)
    return (hit[a] - hit[b]).sort_index()


def strata(diff):
    totals = diff.groupby(level=[0, 1, 2]).sum()
    return [g.to_numpy() for _, g in totals.groupby(level=[0, 1])]


def exact_limits(groups):
    dist = {0: Fraction(1)}
    for values in groups:
        for _ in values:
            step = collections.defaultdict(Fraction)
            for total, prob in dist.items():
                for v in values:
                    step[total + int(v)] += prob / len(values)
            dist = step
    limits = []
    for level in (Fraction(1, 40), Fraction(39, 40)):
        cumulative = Fraction(0)
        for total in sorted(dist):
            cumulative += dist[total]
            if cumulative >= level:
                limits.append(total)
                break
    return limits


def seed_limits(groups, seed, draws=5000):
    rng = np.random.default_rng(seed)
    total = np.zeros(draws)
    for v in groups:
        total += v[rng.integers(0, len(v), (draws, len(v)))].sum(axis=1)
    return np.quantile(total, [0.025, 0.975])


base, imp90, imp72, cal = map(load, (
    "rca_rank_heldout90_v1", "rca_imputation_v1", "rca_order_imputation_v1", "rca_calibration_oracle162_v1"))
rr, b1, bal = "rr16", "burst16p1", "balanced16"
canon, nozero = "canonical", "carry_nozero"
contrasts = {
    "90 cases, main effect, full window": gap(base, rr, b1),
    "90 cases, main effect, 60 s": gap(base, rr, b1, "short60"),
    "90 cases, canonical minus no-zero": gap(imp90, rr, b1, mode=canon) - gap(imp90, rr, b1, mode=nozero),
    "72 cases, canonical minus no-zero (balanced vs sorted)":
        gap(imp72, bal, rr, mode=canon) - gap(imp72, bal, rr, mode=nozero),
    "162 cases, canonical minus oracle":
        gap(cal, rr, b1, mode="policy_canonical_pre") - gap(cal, rr, b1, mode="oracle_full_pre"),
}
for name, diff in contrasts.items():
    groups, n = strata(diff), len(diff)
    lo, hi = exact_limits(groups)
    sims = np.array([seed_limits(groups, s) for s in range(1000)])
    match = np.mean((sims[:, 0] == lo) & (sims[:, 1] == hi))
    print(f"{name}: n={n}, estimate {100 * diff.sum() / n:+.2f} pp, exact 95% limits "
          f"[{100 * lo / n:+.2f}, {100 * hi / n:+.2f}]; {match:.1%} of 1,000 seeds (5,000 draws each) give the same limits")

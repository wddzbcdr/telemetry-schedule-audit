"""Shared functions for the supplementary analyses. Written from the paper's method text; imports no study script."""
import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import collections
import re
import warnings
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler, StandardScaler

warnings.filterwarnings("ignore", category=RuntimeWarning)
CASE = re.compile(r"(re\d)(ob|ss|tt)_(.+)_([a-z]+)_(\d+)$")
KEY = ["suite", "system", "fault", "service", "rep"]


def service(name):
    return name.split("_")[0].replace("-db", "")


class Case:
    """One trace on a one-second grid. Schedules see every key; scoring drops the time columns and rescales memory."""

    def __init__(self, folder):
        folder = Path(folder)
        self.name = folder.name
        self.suite, self.system, self.root, self.fault, rep = CASE.match(folder.name).groups()
        self.rep = int(rep)
        frame = pd.read_parquet(folder / "metrics.parquet").set_index("time")
        assert frame.index.is_unique
        start = int(frame.index.min())
        frame = frame.reindex(range(start, int(frame.index.max()) + 1))
        self.inject = int((folder / "inject_time.txt").read_text()) - start
        self.keys = list(frame.columns)
        values = frame.to_numpy(float)
        values[~np.isfinite(values)] = np.nan
        self.keep = np.array([c not in ("time", "time.1", "Time") for c in self.keys])
        self.cols = [c for c, k in zip(self.keys, self.keep) if k]
        self.x = values[:, self.keep].copy()
        self.x[:, [c.endswith("_mem") for c in self.cols]] /= 1e6
        self.n = len(values)
        self.services = [service(c) for c in self.cols]

    def key(self):
        return dict(suite=self.suite, system=self.system, fault=self.fault, service=self.root, rep=self.rep)

    def observed(self, mask):
        return np.where(mask[:, self.keep], self.x, np.nan)


def _block_keys(k, period, block, order):
    cap = k // period
    return order[(block * period * cap + np.arange(period * cap)) % k]


def stagger(case, rotation=0, period=16):
    k = len(case.keys)
    cap, order = k // period, np.argsort(np.array(case.keys), kind="stable")
    t = np.arange(case.n)
    slot = (t - rotation) % period
    first = (t // period) * period * cap + slot * cap
    mask = np.zeros((case.n, k), bool)
    mask[t[:, None], order[(first[:, None] + np.arange(cap)) % k]] = True
    return mask


def burst(case, phase, period=16):
    k = len(case.keys)
    order = np.argsort(np.array(case.keys), kind="stable")
    mask = np.zeros((case.n, k), bool)
    for t in range(phase, case.n, period):
        mask[t, _block_keys(k, period, t // period, order)] = True
    return mask


def balanced(case, period=16):
    """Interleave services within each block, rotating the first service by block."""
    k = len(case.keys)
    cap, order = k // period, np.argsort(np.array(case.keys), kind="stable")
    mask = np.zeros((case.n, k), bool)
    for block in range((case.n + period - 1) // period):
        groups = collections.defaultdict(list)
        for j in _block_keys(k, period, block, order):
            groups[service(case.keys[j])].append(j)
        names = sorted(groups)
        names = names[block % len(names):] + names[: block % len(names)]
        depth = max(map(len, groups.values()))
        sequence = [groups[s][i] for i in range(depth) for s in names if i < len(groups[s])]
        for step in range(period):
            t = block * period + step
            if t < case.n:
                mask[t, sequence[step * cap:(step + 1) * cap]] = True
    return mask


def ffill(a):
    return pd.DataFrame(a).ffill().to_numpy()


def zero(a):
    return np.nan_to_num(a, nan=0.0)


def varies(a):
    """At least two finite values that are not all equal."""
    enough = np.isfinite(a).sum(0) >= 2
    return enough & (np.nanmin(np.where(enough, a, 0), 0) != np.nanmax(np.where(enough, a, 0), 0))


def fit(normal, method="nsigma"):
    """Per-metric eligibility, centre and scale, using scikit-learn's scaler."""
    ok = varies(normal)
    centre, scale = np.full(len(ok), np.nan), np.full(len(ok), np.nan)
    if ok.any():
        scaler = (StandardScaler() if method == "nsigma" else RobustScaler()).fit(normal[:, ok])
        centre[ok] = scaler.mean_ if method == "nsigma" else scaler.center_
        scale[ok] = scaler.scale_
    return ok, centre, scale


def post_max(post):
    ok = varies(post)
    top = np.full(len(ok), np.nan)
    top[ok] = np.nanmax(post[:, ok], 0)
    return ok, top


def root_rank(case, scores, catalog):
    """Rank of the injected service. Ties keep source column order. None if the service has no eligible metric."""
    idx = np.flatnonzero(catalog & np.isfinite(scores))
    order = idx[np.argsort(-scores[idx], kind="stable")]
    seen = list(dict.fromkeys(case.services[i] for i in order))
    return seen.index(case.root) + 1 if case.root in seen else None


def group_totals(diff):
    """diff: Series indexed by KEY. One array per system-by-fault stratum, one total per target service."""
    totals = diff.groupby(level=["suite", "system", "fault", "service"]).sum()
    return [g.to_numpy() for _, g in totals.groupby(level=["suite", "system", "fault"])]


def exact_limits(diff):
    """Exact 2.5 and 97.5 percentiles of the grouped-resampling distribution of an integer-valued sum."""
    dist = {0: Fraction(1)}
    for values in group_totals(diff):
        for _ in values:
            step = collections.defaultdict(Fraction)
            for total, prob in dist.items():
                for v in values:
                    step[total + int(v)] += prob / len(values)
            dist = step
    out, cumulative = [], Fraction(0)
    targets = [Fraction(1, 40), Fraction(39, 40)]
    for total in sorted(dist):
        cumulative += dist[total]
        while targets and cumulative >= targets[0]:
            out.append(total)
            targets.pop(0)
    return out


def simulated_limits(diff, draws=10000, seed=20261225):
    rng = np.random.default_rng(seed)
    total = np.zeros(draws)
    for v in group_totals(diff):
        total += v[rng.integers(0, len(v), (draws, len(v)))].sum(1)
    return np.quantile(total, [0.025, 0.975])

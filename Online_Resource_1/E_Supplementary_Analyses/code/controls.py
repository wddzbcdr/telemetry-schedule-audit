"""Part A: reconstruction of the controls whose campaign scripts are not in Online Resource 1.

Usage: python controls.py EXPERIMENT OUT.csv CASE_FOLDER [CASE_FOLDER ...]
EXPERIMENT is one of re1, eligibility, prehistory, backfill, origin, marker.
Each output row is one ranking restricted to the common catalog named in the experiment's docstring.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial, reduce
from pathlib import Path

import numpy as np
import pandas as pd

from common import Case, balanced, burst, ffill, fit, post_max, root_rank, stagger, zero

METHODS = ("nsigma", "baro")


def schedules(case, extra=True):
    out = dict(full=np.ones((case.n, len(case.keys)), bool), rr16=stagger(case), burst16p1=burst(case, 1), burst16p8=burst(case, 8))
    if extra and case.fault in ("cpu", "delay"):
        out["balanced16"] = balanced(case)
    return out


def horizons(case):
    return dict(full=case.n, short60=min(case.n, case.inject + 60))


def score(normal, post, method="nsigma"):
    ok, centre, scale = fit(normal, method)
    ok_post, top = post_max(post)
    return ok & ok_post, (top - centre) / scale


def rows_for(case, cells, **labels):
    """cells: {labels tuple: (eligible, scores)}. All cells share the intersection of eligible metrics."""
    catalog = reduce(np.logical_and, [ok for ok, _ in cells.values()])
    root = np.array([s == case.root for s in case.services])
    for (policy, variant), (ok, s) in cells.items():
        yield dict(case=case.name, **case.key(), **labels, policy=policy, variant=variant, catalog=int(catalog.sum()),
                   all_metrics=len(case.cols), root_metrics_lost=bool((root & ok & ~catalog).any()),
                   rank=root_rank(case, s, catalog), unrestricted_rank=root_rank(case, s, ok))


def re1(case):
    """Catalog: 4 schedules x canonical/no-zero x held/actual post values."""
    for horizon, stop in horizons(case).items():
        for method in METHODS:
            cells = {}
            for policy, mask in schedules(case, False).items():
                obs = case.observed(mask)[:stop]
                held, i = ffill(obs), case.inject
                for name, x in (("canonical", zero(held)), ("nozero", held)):
                    cells[policy, name] = score(x[:i], x[i:], method)
                    cells[policy, "fixed_actual_" + name] = score(x[:i], obs[i:], method)
            yield from rows_for(case, cells, horizon=horizon, method=method)


def eligibility(case):
    """Catalog: the cohort's two schedules x three representations."""
    pair = ("balanced16", "rr16") if case.fault in ("cpu", "delay") else ("rr16", "burst16p1")
    masks = schedules(case)
    for horizon, stop in horizons(case).items():
        for method in METHODS:
            cells = {}
            for policy in pair:
                obs = case.observed(masks[policy])[:stop]
                held, i = ffill(obs), case.inject
                for name, x in (("canonical", zero(held)), ("carry_nozero", held), ("observed_only", obs)):
                    cells[policy, name] = score(x[:i], x[i:], method)
            yield from rows_for(case, cells, horizon=horizon, method=method)


def prehistory(case, start=64):
    """Catalog: all schedules x cold/warm x canonical/no-zero, scored rows from step 64."""
    for horizon, stop in horizons(case).items():
        cells = {}
        for policy, mask in schedules(case).items():
            obs, i = case.observed(mask)[:stop], case.inject - start
            for state, held in (("cold", ffill(obs[start:])), ("warm", ffill(obs)[start:])):
                for name, x in (("canonical", zero(held)), ("nozero", held)):
                    cells[policy, f"{state}_{name}"] = score(x[:i], x[i:])
        yield from rows_for(case, cells, horizon=horizon)


def backfill(case):
    """Catalog: all schedules x canonical, whole-trace backfill and horizon-cropped backfill."""
    for horizon, stop in horizons(case).items():
        cells, i = {}, case.inject
        for policy, mask in schedules(case).items():
            obs = case.observed(mask)
            card = lambda a: pd.DataFrame(a).ffill().bfill().fillna(0.0).to_numpy()
            for name, x in (("canonical", zero(ffill(obs))[:stop]), ("card", card(obs)[:stop]), ("card_cropped", card(obs[:stop]))):
                cells[policy, name] = score(x[:i], x[i:])
        yield from rows_for(case, cells, horizon=horizon)


def guarded(normal):
    """scikit-learn's near-constant test, under which the scale is replaced by one."""
    n = np.isfinite(normal).sum(0)
    mean, var = np.nanmean(normal, 0), np.nanvar(normal, 0)
    eps = np.finfo(float).eps
    return var <= n * eps * var + (n * mean * eps) ** 2


def origin(case):
    """Catalog: per schedule and horizon, 4 transformations x 3 prefix treatments. Post values are actual samples."""
    i, x = case.inject, case.x
    finite = np.isfinite(x[:i])
    d = np.where(finite.any(0), x[:i][finite.argmax(0), np.arange(x.shape[1])], 0.0)
    transforms = dict(identity=(1, 0 * d), add=(1, d), subtract=(1, -d), double=(2, 0 * d))
    for policy, mask in schedules(case).items():
        obs = case.observed(mask)
        held = ffill(obs[:i])
        for horizon, stop in horizons(case).items():
            cells, guards = {}, {}
            for t, (a, b) in transforms.items():
                y, post = held * a + b, obs[i:stop] * a + b
                for name, normal in (("canonical", zero(y)), ("nozero", y), ("sentinel", np.where(np.isnan(y), b, y))):
                    cells[t, name], guards[t, name] = score(normal, post), guarded(normal)
            catalog = reduce(np.logical_and, [ok for ok, _ in cells.values()])
            for (t, name), (_, s) in cells.items():
                clean = catalog & ~guards[t, name] & ~guards["identity", name]
                yield dict(case=case.name, **case.key(), policy=policy, horizon=horizon, transform=t, variant=name,
                           rank=root_rank(case, s, catalog), base_rank=root_rank(case, cells["identity", name][1], catalog),
                           unguarded_rank=root_rank(case, s, clean), unguarded_base_rank=root_rank(case, cells["identity", name][1], clean))


def marker(case):
    """Catalog: per grid, scope and horizon, all schedules x offsets x canonical/no-zero."""
    i = case.inject
    masks = {p: case.observed(m) for p, m in schedules(case).items()}
    for grid, offsets in (("large", (-30, -15, 0, 15, 30)), ("small", (-3, 0, 3))):
        for horizon, stop in horizons(case).items():
            for scope in ("fixed_actual_post", "shifted_window"):
                cells = {}
                for policy, obs in masks.items():
                    held = ffill(obs[:stop])
                    for offset in offsets:
                        cut = i + offset
                        for name, x in (("canonical", zero(held)), ("nozero", held)):
                            post = obs[i + 30:stop] if scope == "fixed_actual_post" else x[cut:]
                            cells[policy, f"{offset}|{name}"] = score(x[:cut], post)
                yield from rows_for(case, cells, grid=grid, horizon=horizon, scope=scope)


def run(name, folder):
    return list(globals()[name](Case(folder)))


if __name__ == "__main__":
    name, out = sys.argv[1:3]
    pattern = "re1*_*" if name == "re1" else "re2*_*"
    folders = [f for root in sys.argv[3:] for f in sorted(Path(root).glob(pattern)) if (f / "metrics.parquet").exists()]
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(partial(run, name), folders) for r in part]
    pd.DataFrame(rows).to_csv(out, index=False)
    print(name, len(folders), "cases", len(rows), "rows")

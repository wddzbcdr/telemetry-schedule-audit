"""Application of the paired audit to RE2 MEM/LOSS and Eadro cases. See PLAN_AUDIT.md.

Usage: python audit_cases.py OUT.csv RE2_MEMLOSS_FOLDER EADRO_FOLDER
EADRO_FOLDER holds SN/ and TT/, each with faults/ (the archive's data folder) and nofault/ (its unpacked fault-free recordings).
"""
import collections
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from common import Case, burst, ffill, fit, post_max, root_rank, service, stagger, zero

PERIOD, NORMAL, RATE, LIMITS = 16, 720, 4, dict(ample=100_000, queue64=64)
NAMES = {"nginx-thrift": "nginx-web-server"}


class Recorded(Case):
    """Eadro case: fault-free seconds, then the fault seconds."""

    def __init__(self, system, normal, post, root, fault):
        self.suite, self.system, self.root, self.fault, self.rep = "eadro", system, root, fault, 1
        self.name = f"eadro{system}_{root}_{fault}"
        frame = pd.concat([normal, post])
        self.inject, self.n = len(normal), len(frame)
        self.keys = self.cols = list(frame.columns)
        self.keep, self.x = np.ones(len(self.keys), bool), frame.to_numpy(float)
        assert np.isfinite(self.x).all()
        self.services = [service(c) for c in self.cols]


def recording(folder):
    parts = {}
    for f in sorted(Path(folder).glob("*.csv")):
        t = pd.read_csv(f).set_index("timestamp")
        for c in t:
            parts[f"{f.stem}_{c}"] = t[c]
    frame = pd.DataFrame(parts)
    assert (np.diff(frame.index) == 1).all()
    return frame


def eadro(folder, system, normal_run=0):
    base = Path(folder) / system.upper()
    normal = recording(sorted((base / "nofault").glob("*/metrics"))[normal_run]).iloc[:NORMAL]
    for f in sorted((base / "faults").glob("*fault-*.json")):
        run = recording(f.with_name(f.stem.replace(".fault-", ".")) / "metrics")
        for x in json.loads(f.read_text())["faults"]:
            root = x["name"].split("_")[1] if "_" in x["name"] else x["name"].removeprefix("socialnetwork-").rsplit("-", 1)[0]
            root = NAMES.get(root, root)
            post = run[(run.index >= x["start"]) & (run.index < x["start"] + x["duration"])]
            yield Recorded(system, normal[run.columns], post, root, x["fault"].replace("_", "-"))


def trim(case):
    case.n -= case.n % PERIOD
    case.x = case.x[: case.n]
    return case


def target(case, rotation):
    """All selected keys of a service share one hashed offset."""
    offset = np.array([(int(hashlib.sha256(service(c).encode()).hexdigest(), 16) + rotation) % PERIOD for c in case.keys])
    base, mask = burst(case, 0), np.zeros((case.n, len(case.keys)), bool)
    for s in range(0, case.n, PERIOD):
        keys = np.flatnonzero(base[s])
        mask[s + offset[keys], keys] = True
    return mask


SCHEDULES = dict(target=target, burst=burst, key=stagger)


def block_counts(mask):
    return mask.reshape(-1, PERIOD, mask.shape[1]).sum(1)


def batches(case, mask):
    """Second -> scored-column indices of its finite readings, services in order of first appearance."""
    obs = case.observed(mask)
    first = {s: i for i, s in reversed(list(enumerate(case.services)))}
    place = np.array([first[s] for s in case.services])
    for t in range(case.n):
        idx = np.flatnonzero(np.isfinite(obs[t]))
        yield t, idx[np.argsort(place[idx], kind="stable")]


class Queue:
    """Fixed-rate server in trace time. A record occupies its place until its service ends."""

    def __init__(self, rate, limit):
        self.step, self.limit, self.free, self.ends, self.delays, self.depth = 1 / rate, limit, 0.0, collections.deque(), [], 0

    def offer(self, t, count):
        while self.ends and self.ends[0] <= t:
            self.ends.popleft()
        taken = min(count, self.limit - len(self.ends))
        for _ in range(taken):
            self.free = max(self.free, t) + self.step
            self.ends.append(self.free)
            self.delays.append(self.free - t)
        self.depth = max(self.depth, len(self.ends))
        return taken


def link(case, mask):
    """Readings accepted by each receiver, and link statistics."""
    rate = RATE * mask.sum() / case.n
    out, sent, peak = {}, 0, 0
    queues = {name: Queue(rate, limit) for name, limit in LIMITS.items()}
    arrays = {name: np.full(case.x.shape, np.nan) for name in LIMITS}
    for t, idx in batches(case, mask):
        sent, peak = sent + len(idx), max(peak, len(idx))
        for name, q in queues.items():
            taken = idx[: q.offer(t, len(idx))]
            arrays[name][t, taken] = case.x[t, taken]
    for name, q in queues.items():
        out[name] = arrays[name], dict(sent=sent, accepted=len(q.delays), peak=peak, delay_p95=float(np.quantile(q.delays, 0.95)), depth=q.depth)
    return out


def rankings(case, obs):
    held, i = ffill(obs), case.inject
    root = np.array([s == case.root for s in case.services])
    horizons = dict(full=case.n) | (dict(short60=i + 60) if case.suite == "re2" else {})
    for representation, x in (("zero", zero(held)), ("nozero", held)):
        for horizon, stop in horizons.items():
            ok_post, top = post_max(x[i:stop])
            for method in ("nsigma", "baro"):
                ok, centre, scale = fit(x[:i], method)
                ok &= ok_post
                yield dict(representation=representation, horizon=horizon, method=method, metrics=int(ok.sum()),
                           root_eligible=bool((ok & root).any()), rank=root_rank(case, (top - centre) / scale, ok))


def run(case):
    case, rows = trim(case), []
    full = np.ones((case.n, len(case.keys)), bool)
    for r in rankings(case, case.observed(full)):
        rows.append(dict(schedule="full", rotation=0, receiver="none", **r))
    for rotation in range(PERIOD):
        masks = {s: f(case, rotation) for s, f in SCHEDULES.items()}
        for m in masks.values():
            assert (block_counts(m) == block_counts(masks["burst"])).all()
        for s, m in masks.items():
            for receiver, (obs, stats) in link(case, m).items():
                rows += [dict(schedule=s, rotation=rotation, receiver=receiver, **stats, **r) for r in rankings(case, obs)]
    return [dict(case=case.name, **case.key(), **r) for r in rows]


def load(re2, eadro_folder, normal_run=0):
    yield from (Case(f) for f in sorted(Path(re2).glob("re2*_*")) if (f / "metrics.parquet").exists())
    for system in ("sn", "tt"):
        yield from eadro(eadro_folder, system, normal_run)


if __name__ == "__main__":
    out, re2, folder = sys.argv[1:4]
    cases = list(load(re2, folder))
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(run, cases) for r in part]
    pd.DataFrame(rows).to_csv(out, index=False)
    print(len(cases), "cases", len(rows), "rows")

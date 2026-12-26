"""Checks added after the outcomes of audit_decide.py were known. Usage: python audit_sensitivity.py audit_cases.csv(.gz) OUT.csv

N-sigma, full window. Service-level offset (A) against synchronized (B): full-acquisition hits, single phases, loss with three denominators,
and t intervals that put every fault of one service in one cluster, with systems as strata.
"""
import sys

import numpy as np
import pandas as pd
from scipy import stats

from common import KEY

d = pd.read_csv(sys.argv[1])
d["hit"] = (d["rank"] == 1).astype(int)
d["cohort"] = d.suite.where(d.suite == "re2", d.suite + "_" + d.system)
d = d[(d.method == "nsigma") & (d.horizon == "full")]
rows = []
for (cohort, rep), x in d.groupby(["cohort", "representation"]):
    n, full = x.case.nunique(), int(x[x.schedule == "full"].hit.sum())
    for receiver in ("ample", "queue64"):
        a, b = (x[(x.receiver == receiver) & (x.schedule == s)].set_index(KEY + ["rotation"]).sort_index() for s in ("target", "burst"))
        gap = a.hit - b.hit
        clusters = gap.groupby(["system", "service"]).sum()
        strata = [g.to_numpy() for _, g in clusters.groupby("system")]
        half = stats.t.ppf(0.975, sum(len(g) - 1 for g in strata)) * np.sqrt(sum(len(g) * g.var(ddof=1) for g in strata))
        to_points = 100 / 16 / n
        by_phase, target = gap.groupby("rotation").sum() / n * 100, b.groupby(KEY).root_eligible.mean()
        rows.append(dict(cohort=cohort, receiver=receiver, representation=rep, n=n, full_hits=full, A_hits=a.hit.sum() / 16, B_hits=b.hit.sum() / 16,
                         gap_pp=gap.sum() * to_points, service_lo_pp=(gap.sum() - half) * to_points, service_hi_pp=(gap.sum() + half) * to_points,
                         clusters=len(clusters), phases_beyond_5pp=int((by_phase.abs() > 5).sum()), A_only=int((gap > 0).sum()), B_only=int((gap < 0).sum()),
                         B_lost_records_pct=100 * (1 - b.accepted.sum() / b.sent.sum()), B_lost_mean_pct=100 * (1 - b.accepted / b.sent).mean(),
                         B_target_rankable_pct=100 * b.root_eligible.mean(), B_cases_target_never_rankable=int((target == 0).sum())))
out = pd.DataFrame(rows)
out.to_csv(sys.argv[2], index=False)
print(out.round(2).to_string())

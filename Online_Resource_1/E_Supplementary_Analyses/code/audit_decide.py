"""Support check, intervals and Algorithm 1 outcomes. Usage: python audit_decide.py audit_cases.csv OUT_PREFIX"""
import sys

import numpy as np
import pandas as pd
from scipy import stats

from common import KEY, group_totals, simulated_limits
from decision_rule import classify

d = pd.read_csv(sys.argv[1])
d["hit"] = (d["rank"] == 1).astype(int)
d["cohort"] = d.suite.where(d.suite == "re2", d.suite + "_" + d.system)


def interval(diff, n):
    """Stratified cluster t interval for the sum of diff over n cases."""
    groups = group_totals(diff)
    var = sum(len(g) / (len(g) - 1) * ((g - g.mean()) ** 2).sum() for g in groups)
    half = stats.t.ppf(0.975, sum(len(g) - 1 for g in groups)) * np.sqrt(var)
    return (diff.sum() - half) / n, (diff.sum() + half) / n


rows = []
for (cohort, receiver, method, horizon), x in d[d.schedule != "full"].groupby(["cohort", "receiver", "method", "horizon"]):
    n = x.case.nunique()
    for a in ("target", "key"):
        for rep in ("zero", "nozero"):
            y = x[x.representation == rep]
            p, q = (y[y.schedule == s].set_index(KEY + ["rotation"]).sort_index() for s in (a, "burst"))
            gap = p.hit - q.hit
            per_case, by = gap.groupby(KEY).sum(), gap.groupby("rotation").sum()
            lo, hi = interval(per_case, n)
            blo, bhi = simulated_limits(per_case)
            sup = min(p.root_eligible.mean(), q.root_eligible.mean())
            rows.append(dict(cohort=cohort, receiver=receiver, method=method, horizon=horizon, A=a, representation=rep, n=n,
                             A_hits=p.hit.sum() / 16, B_hits=q.hit.sum() / 16, gap=gap.sum() / 16, gap_pp=100 * gap.sum() / 16 / n,
                             lo_pp=100 * lo / 16, hi_pp=100 * hi / 16, boot_lo=100 * blo / 16 / n, boot_hi=100 * bhi / 16 / n,
                             gap_min=by.min(), gap_max=by.max(), A_only=(gap > 0).sum() / 16, B_only=(gap < 0).sum() / 16,
                             A_eligible=100 * p.root_eligible.mean(), B_eligible=100 * q.root_eligible.mean(), supported=sup >= 0.95,
                             A_lost=100 * (1 - p.accepted.sum() / p.sent.sum()), B_lost=100 * (1 - q.accepted.sum() / q.sent.sum()),
                             A_peak=p.peak.max(), B_peak=q.peak.max()))
out = pd.DataFrame(rows)
out.to_csv(sys.argv[2] + "_comparisons.csv", index=False)
labels = []
for k, g in out.groupby(["cohort", "receiver", "method", "horizon", "A"]):
    pick = lambda lo, hi: classify([(str(k), r.representation, r.supported, r[lo], r[hi]) for _, r in g.iterrows()])
    primary = k[0] in ("re2", "eadro_sn") and k[2:] == ("nsigma", "full", "target")
    labels.append(dict(zip(["cohort", "receiver", "method", "horizon", "A"], k)) | dict(primary=primary, outcome=pick("lo_pp", "hi_pp"), outcome_bootstrap=pick("boot_lo", "boot_hi")))
labels = pd.DataFrame(labels).sort_values(["primary", "cohort"], ascending=False)
labels.to_csv(sys.argv[2] + "_outcomes.csv", index=False)
pd.set_option("display.width", 300, "display.max_columns", 40)
print(d[d.schedule == "full"].groupby(["cohort", "method", "horizon", "representation"]).hit.sum().to_string())
print(out.round(2).to_string())
print(labels.to_string())

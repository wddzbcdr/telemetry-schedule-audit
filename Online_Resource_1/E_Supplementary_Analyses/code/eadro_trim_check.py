"""Rank of the injected service under full acquisition, before and after trimming to complete 16 s blocks.

Eadro cases, N-sigma, full window. Usage: python eadro_trim_check.py EADRO_FOLDER OUT.csv
"""
import sys

import numpy as np
import pandas as pd

from audit_cases import eadro, rankings, trim

rows = []
for system in ("sn", "tt"):
    for case in eadro(sys.argv[1], system):
        row = dict(case=case.name, system=system, service=case.root, fault=case.fault)
        for stage in ("untrimmed", "trimmed"):
            if stage == "trimmed":
                case = trim(case)
            row[f"{stage}_fault_seconds"] = case.n - case.inject
            full = np.ones((case.n, len(case.keys)), bool)
            for r in rankings(case, case.observed(full)):
                if r["method"] == "nsigma":
                    row[f"{stage}_rank_{r['representation']}"] = r["rank"]
        rows.append(row)
out = pd.DataFrame(rows)
ranks = [c for c in out if "_rank_" in c]
out[ranks] = out[ranks].astype("Int64")
out.to_csv(sys.argv[2], index=False)
print((out.set_index("system")[ranks] == 1).groupby("system").sum().to_string())
print(out[(out.untrimmed_rank_zero != out.trimmed_rank_zero) | (out.untrimmed_rank_nozero != out.trimmed_rank_nozero)].to_string())

"""Part F6: CIRCA with canonical input on all 90 DISK/SOCKET cases, 300 s cap.

Usage: python circa_90.py OUT.csv CIRCA_COPY [WORKERS]
CIRCA_COPY is the archived folder with only the cap changed from 15 to 300 s.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

out, folder = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(folder))
import run as archived

(archived.ROOT / "attempts").mkdir(exist_ok=True)


def call(job):
    case, policy = job
    r = archived.launch(case, policy, "canonical")
    return dict(case=case["case"], system=case["system"], fault=case["fault"], policy=policy, status=r["status"],
                error=str(r.get("error") or "")[:120], root_rank=r.get("root_rank"), nonzero_edges=r.get("nonzero"), wall_s=round(r["wall_s"], 1))


jobs = [(c, p) for c in archived.PLAN for p in ("rr16", "burst16p1", "full")]
with ThreadPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else 4) as pool:
    table = pd.DataFrame(pool.map(call, jobs))
table.to_csv(out, index=False)
print(table.groupby(["policy", "system", "status"]).size().unstack(fill_value=0).to_string())

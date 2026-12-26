"""Part F2: repeat every ICA-LiNGAM and CIRCA call that hit the 15 s cap, with a 300 s cap.

Usage: python graph_long_cap.py OUT.json LINGAM_COPY CIRCA_COPY
Both copies are the archived folders with only the cap changed from 15 to 300 s.
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

out, lingam, circa = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()


def timeouts(folder, field):
    found = {}
    for source in (folder / "orig/results.json", folder / "repeat/results.json"):
        for r in json.loads(source.read_text()):
            if r["status"] == "timeout":
                found[r["case"], r["policy"], r[field]] = None
    return list(found)


CALL = {
    "ICA-LiNGAM": "import json, sys, screen as s; c = next(c for c in json.load(open('cases.json')) if c['case'] == sys.argv[1]); "
                  "print('ROW' + json.dumps(s.run_condition(c, *sys.argv[2:])))",
    "CIRCA": "import json, sys, run as s; (s.ROOT / 'attempts').mkdir(exist_ok=True); c = next(c for c in s.PLAN if c['case'] == sys.argv[1]); "
             "print('ROW' + json.dumps(s.launch(c, *sys.argv[2:])))",
}


def call(job):
    method, folder, (case, policy, state) = job
    start = time.monotonic()
    done = subprocess.run([sys.executable, "-c", CALL[method], case, policy, state], cwd=folder, capture_output=True, text=True)
    lines = [x for x in done.stdout.splitlines() if x.startswith("ROW")]
    row = json.loads(lines[-1][3:]) if lines else dict(status="harness_error", error=done.stderr[-2000:])
    keep = {k: row.get(k) for k in ("status", "error_type", "error", "root_rank", "edges", "nonzero", "rows", "keys", "preprocessed_keys")}
    print(method, case, policy, state, row["status"], row.get("root_rank"), round(time.monotonic() - start, 1), flush=True)
    return dict(method=method, case=case, policy=policy, state=state, cap_s=300, wall_s=round(time.monotonic() - start, 1), **keep)


jobs = [("ICA-LiNGAM", lingam, k) for k in timeouts(lingam, "variant")] + [("CIRCA", circa, k) for k in timeouts(circa, "state")]
print(len(jobs), "calls", flush=True)
with ThreadPoolExecutor(3) as pool:
    out.write_text(json.dumps(list(pool.map(call, jobs)), indent=1) + "\n")

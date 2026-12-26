"""Summary of part F5. Usage: python transport_summary.py transport.csv OUT.csv"""
import sys

import pandas as pd

d = pd.read_csv(sys.argv[1])
d["dropped_pct"] = 100 * d["dropped"] / d["records"]
d["requests"] = d["gets"] + d["posts"]
key = ["case", "schedule"]
# settings do not change what the collector sends, so requests, bytes and peaks must be constant within a schedule
assert (d.groupby(key)[["records", "gets", "posts", "peak_records"]].nunique() == 1).all().all()
print(d.groupby(key).agg(runs=("repeat", "size"), records=("records", "first"), requests=("requests", "first"), peak=("peak_records", "first"),
                         kbytes=("bytes", lambda x: x.mean() / 1000), collector_cpu=("collector_cpu_s", "median"),
                         receiver_cpu=("receiver_cpu_s", "median"), missed=("missed_seconds", "sum")).round(3).to_string())
s = d.groupby(["case", "rate_factor", "queue_limit", "schedule"]).agg(
    runs=("repeat", "size"), rate_per_s=("rate_per_s", "first"), dropped_pct=("dropped_pct", "median"), dropped_min=("dropped_pct", "min"),
    dropped_max=("dropped_pct", "max"), depth=("max_depth", "median"), delay_p50=("delay_p50", "median"), delay_p95=("delay_p95", "median"),
    delay_p95_min=("delay_p95", "min"), delay_p95_max=("delay_p95", "max"), delay_max=("delay_max", "max")).round(4)
s.to_csv(sys.argv[2])
print(s.to_string())

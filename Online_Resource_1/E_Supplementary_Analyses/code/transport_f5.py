"""Part F5: loopback transport into a receiver with a configured service rate and queue limit.

Usage: python transport_f5.py OUT.csv RE2_FOLDER CASE [CASE ...]
Endpoint, collector and receiver are separate processes on 127.0.0.1. Metric values are replayed from public traces.
"""
import collections
import hashlib
import json
import math
import random
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

import numpy as np

SECONDS, PERIOD = 96, 16
SCHEDULES, RATES, LIMITS, REPEATS = ("key", "target", "burst"), (1.25, 4, 20), (64, 100_000), 3


def plan(folder, schedule):
    """Seconds -> target -> [(key index, value)]. Every schedule has the same keys in each 16 s block."""
    from common import Case, burst, service, stagger
    case = Case(folder)
    phase0 = burst(case, 0)
    if schedule == "target":
        offset = np.array([int(hashlib.sha256(service(c).encode()).hexdigest(), 16) % PERIOD for c in case.keys])
        mask = np.zeros_like(phase0)
        for s in range(0, SECONDS, PERIOD):
            keys = np.flatnonzero(phase0[s])
            mask[s + offset[keys], keys] = True
    else:
        mask = stagger(case) if schedule == "key" else burst(case, 1)
    count = lambda m: m[:SECONDS].reshape(-1, PERIOD, m.shape[1]).sum(1)
    assert (count(mask) == count(phase0)).all()
    values = np.full((case.n, len(case.keys)), np.nan)
    values[:, case.keep] = case.x
    out = []
    for t in range(SECONDS):
        due = collections.defaultdict(list)
        for j in np.flatnonzero(mask[t]):
            v = values[t, j]
            due[service(case.keys[j])].append((case.keys[j], float(v) if math.isfinite(v) else None))
        out.append(due)
    return out


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def log_message(self, *args):
        pass

    def reply(self, body):
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()


def serve(handler):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    print(server.server_port, flush=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    sys.stdin.readline()


def endpoint(folder, schedule):
    seconds = plan(folder, schedule)

    class H(Handler):
        def do_GET(self):
            _, second, target = self.path.split("/")
            self.reply(json.dumps(seconds[int(second)][unquote(target)], separators=(",", ":")).encode())
    serve(H)


def receiver(rate, limit):
    queue, ready, log = collections.deque(), threading.Condition(), []
    state = dict(dropped=0, depth=0)
    began = []

    class H(Handler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            now = time.monotonic()
            with ready:
                if not began:
                    began.append(time.process_time())
                for _ in body:
                    if len(queue) >= limit:
                        state["dropped"] += 1
                    else:
                        queue.append(now)
                state["depth"] = max(state["depth"], len(queue))
                ready.notify()
            self.reply(b"ok")

    def work():
        free = 0.0
        while True:
            with ready:
                while not queue:
                    ready.wait()
                arrived = queue[0]
            free = max(free, arrived) + 1 / rate  # fixed-rate server; the absolute deadline avoids sleep drift
            time.sleep(max(0, free - time.monotonic()))
            with ready:
                queue.popleft()
            log.append(time.monotonic() - arrived)

    threading.Thread(target=work, daemon=True).start()
    serve(H)
    while queue:
        time.sleep(0.02)
    cpu = time.process_time() - began[0]
    d = np.array(log)
    print(json.dumps(dict(dropped=state["dropped"], max_depth=state["depth"], served=len(d), receiver_cpu_s=cpu,
                          delay_p50=float(np.quantile(d, .5)), delay_p95=float(np.quantile(d, .95)), delay_max=float(d.max()))), flush=True)



def collect(folder, schedule, get_port, post_port, start):
    due_targets = [list(s) for s in plan(folder, schedule)]
    source, sink = HTTPConnection("127.0.0.1", get_port), HTTPConnection("127.0.0.1", post_port)
    for c in (source, sink):
        c.connect()
    sent = collections.Counter()
    size = [0]
    for c in (source, sink):  # count the application bytes that this client writes
        original = c.send
        c.send = lambda data, original=original: (size.__setitem__(0, size[0] + len(data)), original(data))[1]

    def call(c, method, path, body=None):
        c.request(method, path, body)
        r = c.getresponse()
        data = r.read()
        assert r.status == 200
        # response head as received: status line, headers and blank line
        size[0] += len(f"HTTP/1.1 200 {r.reason}\r\n") + sum(len(k) + len(v) + 4 for k, v in r.getheaders()) + 2 + len(data)
        return data

    peak = missed = 0
    cpu = time.process_time()
    for t, targets in enumerate(due_targets):
        time.sleep(max(0, start + t - time.monotonic()))
        records = []
        for target in targets:
            records += json.loads(call(source, "GET", f"/{t}/{quote(target)}"))
            sent["gets"] += 1
        records = [r for r in records if r[1] is not None]
        if records:
            call(sink, "POST", "/", json.dumps(records, separators=(",", ":")).encode())
            sent["posts"] += 1
        sent["records"] += len(records)
        peak = max(peak, len(records))
        missed += time.monotonic() > start + t + 1
    print(json.dumps(dict(sent, planned=None, bytes=size[0], peak_records=peak, missed_seconds=missed, collector_cpu_s=time.process_time() - cpu)))


def one(job):
    folder, schedule, factor, limit, repeat = job
    mean = sum(len(v) for s in plan(folder, schedule) for v in s.values()) / SECONDS
    rate = factor * mean
    go = lambda *a: subprocess.Popen([sys.executable, __file__, *map(str, a)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    a, b = go("--endpoint", folder, schedule), go("--receiver", rate, limit)
    ports = [int(p.stdout.readline()) for p in (a, b)]
    c = go("--collect", folder, schedule, *ports, time.monotonic() + 6)
    sent = json.loads(c.communicate()[0].splitlines()[-1])
    got = json.loads(b.communicate("\n")[0].splitlines()[-1])
    a.communicate("\n")
    assert got["served"] + got["dropped"] == sent["records"]
    sent["planned"] = round(mean * SECONDS)
    row = dict(case=Path(folder).name, schedule=schedule, rate_factor=factor, rate_per_s=rate, queue_limit=limit, repeat=repeat, **sent, **got)
    print(*[row[k] for k in ("case", "schedule", "rate_factor", "queue_limit", "repeat", "peak_records", "dropped", "delay_p95", "missed_seconds")], flush=True)
    return row


if __name__ == "__main__":
    if sys.argv[1] == "--endpoint":
        endpoint(*sys.argv[2:])
    elif sys.argv[1] == "--receiver":
        receiver(float(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1] == "--collect":
        collect(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]))
    else:
        import pandas as pd
        jobs = [(str(Path(sys.argv[2]) / c), s, f, q, r) for c in sys.argv[3:] for s in SCHEDULES for f in RATES for q in LIMITS for r in range(REPEATS)]
        random.Random(20261225).shuffle(jobs)
        with ThreadPoolExecutor(18) as pool:
            pd.DataFrame(pool.map(one, jobs)).to_csv(Path(sys.argv[1]), index=False)

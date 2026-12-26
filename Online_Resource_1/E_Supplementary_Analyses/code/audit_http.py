"""Rotation 1 of every audit case through real loopback HTTP requests. Usage: python audit_http.py OUT.csv RE2_MEMLOSS_FOLDER EADRO_FOLDER

One GET per service with due keys and one POST per second with finite readings. Queue accounting is in trace time, so this counts requests,
bytes and accepted records. It does not measure wall-clock delay or CPU.
"""
import json
import sys
import threading
from concurrent.futures import ProcessPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote

import numpy as np
import pandas as pd

from audit_cases import LIMITS, RATE, SCHEDULES, Queue, link, load, trim


class Handler(BaseHTTPRequestHandler):
    protocol_version, disable_nagle_algorithm, wbufsize = "HTTP/1.1", True, -1

    def log_message(self, *args):
        pass

    def reply(self, body):
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(handler):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def chain(case, mask):
    column = {c: j for j, c in enumerate(case.cols)}
    order = list(dict.fromkeys(case.services))
    values = np.where(mask[:, case.keep], case.x, np.nan)
    received = {name: np.full(case.x.shape, np.nan) for name in LIMITS}
    queues = {name: Queue(RATE * mask.sum() / case.n, limit) for name, limit in LIMITS.items()}

    class Source(Handler):
        def do_GET(self):
            _, t, s = self.path.split("/")
            t, s = int(t), unquote(s)
            due = [j for j in np.flatnonzero(mask[t][case.keep]) if case.services[j] == s]
            self.reply(json.dumps([[case.cols[j], float(values[t, j]) if np.isfinite(values[t, j]) else None] for j in due], separators=(",", ":")).encode())

    class Sink(Handler):
        def do_POST(self):
            t, records = int(self.path[1:]), json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            for name, q in queues.items():
                for key, v in records[: q.offer(t, len(records))]:
                    received[name][t, column[key]] = v
            self.reply(b"ok")

    servers = serve(Source), serve(Sink)
    source, sink = (HTTPConnection("127.0.0.1", s.server_port) for s in servers)
    size = [0]
    for c in (source, sink):
        c.connect()
        original = c.send
        c.send = lambda data, original=original: (size.__setitem__(0, size[0] + len(data)), original(data))[1]

    def call(c, method, path, body=None):
        c.request(method, path, body)
        r = c.getresponse()
        data = r.read()
        assert r.status == 200
        size[0] += len(f"HTTP/1.1 200 {r.reason}\r\n") + sum(len(k) + len(v) + 4 for k, v in r.getheaders()) + 2 + len(data)
        return data

    gets = posts = 0
    kept = mask[:, case.keep]
    for t in np.flatnonzero(kept.any(1)):
        due = {case.services[j] for j in np.flatnonzero(kept[t])}
        records = []
        for s in order:
            if s in due:
                records += json.loads(call(source, "GET", f"/{t}/{quote(s)}"))
                gets += 1
        records = [r for r in records if r[1] is not None]
        if records:
            call(sink, "POST", f"/{t}", json.dumps(records, separators=(",", ":")).encode())
            posts += 1
    for c in (source, sink):
        c.close()
    for s in servers:
        s.shutdown()
        s.server_close()
    return received, dict(gets=gets, posts=posts, bytes=size[0])


def run(case):
    case, rows = trim(case), []
    for s, f in SCHEDULES.items():
        mask = f(case, 1)
        received, stats = chain(case, mask)
        model = link(case, mask)
        same = all(np.array_equal(received[name], model[name][0], equal_nan=True) for name in LIMITS)
        rows.append(dict(case=case.name, **case.key(), schedule=s, **stats, sent=model["ample"][1]["sent"], peak=model["ample"][1]["peak"],
                         accepted64=model["queue64"][1]["accepted"], identical_to_model=same))
    return rows


if __name__ == "__main__":
    cases = list(load(*sys.argv[2:4]))
    with ProcessPoolExecutor(4) as pool:
        rows = [r for part in pool.map(run, cases) for r in part]
    d = pd.DataFrame(rows)
    d.to_csv(sys.argv[1], index=False)
    print(len(cases), "cases", len(d), "runs", int((d.gets + d.posts).sum()), "requests, accepted records identical to the queue model:", bool(d.identical_to_model.all()))

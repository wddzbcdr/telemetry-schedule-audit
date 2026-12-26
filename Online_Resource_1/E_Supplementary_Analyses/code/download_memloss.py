"""Download the 90 RE2 MEM and LOSS cases (metrics and injection time only) at the pinned RCAEval Parquet revision."""
import hashlib
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REVISION = "8b6c06a7a15bcecdbf70b611a13b789c5925dc17"
API = f"https://huggingface.co/api/datasets/phamquiluan/RCAEval/tree/{REVISION}?limit=1000"
FILES = f"https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/{REVISION}/"


def read(url):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read(), r.headers
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    names, url = [], API
    while url:
        body, headers = read(url)
        names += [x["path"] for x in json.loads(body) if x["type"] == "directory"]
        link = headers.get("Link") or ""
        url = link.split(";")[0].strip(" <>") if 'rel="next"' in link else None
    cases = sorted(n for n in names if re.match(r"re2(ob|ss|tt)_.+_(mem|loss)_\d+$", n))
    assert len(cases) == 90, len(cases)

    def fetch(rel):
        path = out / rel
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            part = path.with_name(path.name + ".part")
            part.write_bytes(read(FILES + rel)[0])
            part.rename(path)
        return f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {rel}"

    rels = [f"{c}/{f}" for c in cases for f in ("inject_time.txt", "metrics.parquet")]
    with ThreadPoolExecutor(8) as pool:
        lines = list(pool.map(fetch, rels))
    (out / "SOURCE_SHA256SUMS").write_text("\n".join(lines) + "\n")
    print(len(lines), "files")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

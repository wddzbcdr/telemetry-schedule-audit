"""Check study files without executing any code embedded in the evidence CSV."""
import argparse
import ast
import base64
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OR = ROOT / "Online_Resource_1"
EV = ROOT / "evidence"
CSV_HASH = "35dce53ff66e14052b60d19892df1a2095ba645ac36cc7f98bb81d947c792703"
GUIDE_HASH = "a7424f30758aceb53783d65bbee859e130824507571fd348f885943c452fb303"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(b):
    return sha256(b).hexdigest()


def safe(name):
    p = PurePosixPath(name)
    require(p.parts and not p.is_absolute() and ".." not in p.parts and "\\" not in name,
            f"Unsafe path {name!r}")
    return str(p)


def manifest(data, parent="."):
    found = {}
    for line in data.decode().splitlines():
        h, name = line.split(None, 1)
        name = safe(str(PurePosixPath(parent) / safe(name)))
        require(name not in found and re.fullmatch("[0-9a-f]{64}", h), name)
        found[name] = h
    return found


def study():
    data = (EV / "OR1_02_Evidence.csv").read_bytes()
    require(digest(data) == CSV_HASH, "Evidence CSV differs from the review copy")
    chunks, first = {}, {}
    rows = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    for number, row in enumerate(rows, 1):
        key, fmt, body = row["id"], row["format"], row["content"]
        parts = chunks.setdefault(key, [])
        meta = first.setdefault(key, row)
        require(int(row["part"]) == len(parts)+1 and fmt == meta["format"], key)
        if fmt == "utf8":
            value = json.loads(body).encode()
        else:
            require(body.startswith("|"), key)
            if fmt == "base64":
                value = base64.b64decode(body[1:], validate=True)
            else:
                value = (body[1:] + {"lineLF":"\n", "lineCRLF":"\r\n", "last":""}[fmt]).encode()
        parts.append(value)
    require(number == 64877 and len(chunks) == 349, "Record count")
    files = {}
    for key, parts in chunks.items():
        row, b = first[key], b"".join(parts)
        name = safe(row["path"])
        require(digest(b) == row["sha256"] and len(b) == int(row["bytes"]), key)
        if key == "GUIDE":
            require(digest(b) == GUIDE_HASH, key)
            continue
        require(name not in files and (OR/name).read_bytes() == b, name)
        files[name] = b
        if name.endswith(".png"):
            require((EV / Path(name).name).read_bytes() == b, name)
    require(len(files) == 348, "Study file count")
    expected = manifest(files["SHA256SUMS.txt"])
    require(expected == {n:digest(b) for n,b in files.items() if n != "SHA256SUMS.txt"},
            "Study manifest")
    print("PASS  64,877 CSV records, GUIDE, 348 study files, 347 manifest entries, 3 PNGs")
    return files


def archives(files):
    names = {"MANIFEST.sha256", "MANIFEST_SHA256SUMS", "ARTIFACT_SHA256SUMS", "ARTIFACT_SHA256SUMS.txt"}
    count = members = scripts = gz = 0
    for path, data in files.items():
        if path.endswith(".zip"):
            count += 1
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                inner = {}
                for item in z.infolist():
                    if item.is_dir():
                        continue
                    name = safe(item.filename)
                    require(name not in inner, name)
                    inner[name] = z.read(item)
            m, = [n for n in inner if Path(n).name in names]
            require(manifest(inner[m], Path(m).parent) ==
                    {n:digest(b) for n,b in inner.items() if n != m}, path)
            members += len(inner)
            if Path(path).name.startswith("primary_"):
                for n,b in inner.items():
                    require((ROOT/"primary"/n).read_bytes() == b, n)
        else:
            inner = {path:data}
        for n,b in inner.items():
            if n.endswith(".py"):
                ast.parse(b, n)
                scripts += 1
            if n.endswith(".gz"):
                gzip.decompress(b)
                gz += 1
    require((count,members,scripts,gz) == (8,475,106,16), "Nested file counts")
    print("PASS  8 archive manifests, 475 members, 106 Python sources, 16 gzip streams, primary mirror")


def run(folder, *args):
    result = subprocess.run([sys.executable, "-B", *args], cwd=folder,
                            stdout=subprocess.PIPE, check=True)
    if args[0] == "offline_verify.py":
        report = json.loads(result.stdout)
        require(report["status"] == "PASS" and report["total_checks"] == 59204, "Primary audit")
        print("PASS  59,204 checks on compact records")
    elif args[0] == "test_decision_rule.py":
        print(result.stdout.decode().strip())
    else:
        print(result.stdout.decode().strip().splitlines()[-1])
    return result.stdout


def offline(files):
    run(ROOT/"primary", "preflight.py", "--offline-only")
    run(ROOT/"primary", "offline_verify.py")
    run(OR/"E_Supplementary_Analyses"/"code", "test_decision_rule.py")
    with tempfile.TemporaryDirectory() as tmp:
        zdata, = [b for n,b in files.items() if Path(n).name.startswith("S25_") and n.endswith(".zip")]
        with zipfile.ZipFile(io.BytesIO(zdata)) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                path = Path(tmp)/safe(info.filename)
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(z.read(info))
        result = run(tmp, "audit.py")
        require(result == (Path(tmp)/"expected_audit.txt").read_bytes(), "S25 stdout")
        print("PASS  S25 output matches expected_audit.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Run packaged standard-library audits")
    parser.add_argument("--rebuild", action="store_true", help="Run Appendix F (requires scientific packages)")
    args = parser.parse_args()
    files = study()
    archives(files)
    for name,h in manifest((ROOT/"SHA256SUMS").read_bytes()).items():
        require(digest((ROOT/name).read_bytes()) == h, name)
    print("PASS  repository checksums")
    run(ROOT/"scripts", "check_results.py")
    if args.offline:
        offline(files)
    if args.rebuild:
        run(OR/"F_Paired_Comparisons", "rebuild.py")


if __name__ == "__main__":
    main()

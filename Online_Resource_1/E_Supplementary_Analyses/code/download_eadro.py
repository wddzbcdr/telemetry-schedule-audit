"""Download the Eadro archives (Zenodo 10.5281/zenodo.7615394) and lay them out for audit_cases.py. Usage: python download_eadro.py EADRO_FOLDER"""
import hashlib
import io
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

MD5 = dict(SN="4c523faf64770b1e9a709cdd610e07c4", TT="2d77861e4a025781e598d51866fd6f4e")
out = Path(sys.argv[1])
for name, md5 in MD5.items():
    with urllib.request.urlopen(f"https://zenodo.org/api/records/7615394/files/{name}%20Dataset.zip/content", timeout=600) as r:
        body = r.read()
    assert hashlib.md5(body).hexdigest() == md5, name
    raw = out / f"{name}_raw"
    zipfile.ZipFile(io.BytesIO(body)).extractall(raw)
    base = out / name
    base.mkdir(parents=True, exist_ok=True)
    shutil.move(raw / f"{name} Dataset" / "data", base / "faults")
    for archive in sorted((raw / f"{name} Dataset" / "no fault").glob("*.tar.xz")):
        with tarfile.open(archive) as t:
            t.extractall(base / "nofault", filter="data")
    shutil.rmtree(raw)
    print(name, len(list((base / "faults").glob("*fault-*.json"))), "fault recordings,", len(list((base / "nofault").glob("*/metrics"))), "fault-free")

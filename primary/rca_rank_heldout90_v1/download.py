"""All predeclared 90 disk/socket RC2 cases. Public, pinned source; no credentials."""
from pathlib import Path
import json,urllib.request,hashlib,zipfile,time
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent;SRC=ROOT/'source'
BASE='https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/8b6c06a7a15bcecdbf70b611a13b789c5925dc17/'
WURL='https://files.pythonhosted.org/packages/fc/c5/297bb3a04565473bb0755612271a301ff0eb31abc12153b04cdabd198fa8/rcaeval-1.12.3-py3-none-any.whl'
WHASH='630903eb3ddb353e814d8cad811ae0c0f07be24979070e804899b7dea4e99d2f'
SRC.mkdir(exist_ok=True)
wheel=SRC/'rcaeval-1.12.3-py3-none-any.whl'
if not wheel.exists():urllib.request.urlretrieve(WURL,wheel)
assert hashlib.sha256(wheel.read_bytes()).hexdigest()==WHASH
with zipfile.ZipFile(wheel) as z:z.extractall(SRC/'wheel')
def get(rel):
    p=SRC/rel;p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():return
    tmp=p.with_suffix(p.suffix+'.part')
    for attempt in range(3):
       try:
        with urllib.request.urlopen(BASE+rel+'?download=true',timeout=120) as r,tmp.open('wb') as f:
          while b:=r.read(1024*1024):f.write(b)
        tmp.replace(p);return
       except Exception:
        if attempt==2:raise
        time.sleep(1+attempt)
cases=json.loads((ROOT/'case_plan.json').read_text())
rels=[f"{c['case']}/{f}" for c in cases for f in ['metrics.parquet','inject_time.txt']]
with ThreadPoolExecutor(max_workers=12) as ex:list(ex.map(get,rels))
print('Downloaded/verified existence',len(rels),'files')

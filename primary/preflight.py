"""Verify packaged files, exact environment and optional downloaded public input source."""
from pathlib import Path
import hashlib,sys,zipfile,argparse,platform,importlib.metadata as md
R=Path(__file__).resolve().parent
BASE_STAGES=['rca_rank_heldout90_v1','rca_order_v1']
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while (b:=f.read(1024*1024)):h.update(b)
 return h.hexdigest()
def verify_manifest(base,filename,*,entry_root=None):
 base=Path(base);lines=(base/filename).read_text().splitlines();bad=[]
 root=base if entry_root is None else Path(entry_root)
 for line in lines:
  if not line.strip() or line.startswith('#'):continue
  exp,rel=line.split(maxsplit=1);p=root/rel.strip()
  if not p.is_file():bad.append((str(p),'missing'))
  elif digest(p)!=exp:bad.append((str(p),'hash mismatch'))
 if bad:raise AssertionError(f'{base.name}/{filename}: {len(bad)} mismatches, first 5 {bad[:5]}')
 print(f'OK {base.name}/{filename}: {len(lines)} entries')
def env(allow=False):
 issues=[]
 if sys.version_info[:3]!=(3,12,16):issues.append(f'Python {platform.python_version()} != 3.12.16')
 for line in (R/'requirements.lock.txt').read_text().splitlines():
  if line.startswith('#') or not line.strip():continue
  n,want=line.split('==')
  try:got=md.version(n)
  except md.PackageNotFoundError:got='missing'
  if want!=got:issues.append(f'{n} {got} != {want}')
 print('environment',platform.platform(),platform.python_version(), 'exact pins' if not issues else issues)
 if issues and not allow:raise RuntimeError('Environment differs; install exact lock or use explicit --allow-env-mismatch (no byte-exact claim).')
def sources():
 for s in BASE_STAGES:
  d=R/s;verify_manifest(d,'SOURCE_SHA256SUMS')
  w=d/'source'/'rcaeval-1.12.3-py3-none-any.whl';ex=d/'source'/'wheel'
  with zipfile.ZipFile(w) as z:
   for n in z.namelist():
    if n.endswith('/'):continue
    p=ex/n
    if not p.is_file() or p.read_bytes()!=z.read(n):raise AssertionError(f'extracted wheel mismatch: {s}/{n}')
  print('OK extracted official wheel',s)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',action='store_true');p.add_argument('--offline-only',action='store_true');p.add_argument('--allow-env-mismatch',action='store_true');a=p.parse_args()
 verify_manifest(R,'MANIFEST_SHA256SUMS')
 if not a.offline_only:env(a.allow_env_mismatch)
 if a.source:sources()

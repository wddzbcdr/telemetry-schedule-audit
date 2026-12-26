"""Fresh-extraction raw-to-checkpoint smoke chain for eight expected checkpoint hashes."""
from pathlib import Path
import json,subprocess,sys,os,time,argparse
from preflight import R,digest,env,sources
p=argparse.ArgumentParser();p.add_argument('--allow-env-mismatch',action='store_true');args=p.parse_args()
env(args.allow_env_mismatch);sources()
expected=json.loads((R/'smoke_expected.json').read_text())
if any((R/x['stage']/x['relative_output']).exists() for x in expected):
 raise RuntimeError('Run smoke in fresh extraction with no existing smoke outputs; do not overwrite checkpoints.')
results=[]
for x in expected:
 stage=R/x['stage'];out=stage/x['relative_output'];out.parent.mkdir(exist_ok=True)
 c=repr(x['case']);kind=x['kind']
 if kind=='original':
  code=f"import campaign as m; c={c}; r=m.run_case(c); m.write_case(c,r,m.ROOT/{x['relative_output']!r})"
 elif kind=='sensitivity':code=f"import sensitivity as m; print(m.run({c}))"
 elif kind=='sweep':code=f"import sweep as m; print(m.run({c}))"
 elif kind=='calibration':code=f"import calibration as m; print(m.run({c}))"
 else:raise AssertionError(kind)
 begin=time.monotonic()
 subprocess.run([sys.executable,'-c',code],cwd=stage,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'),check=True)
 got=digest(out);ok=got==x['sha256']
 results.append({'stage':x['stage'],'case':x['case']['case'],'expected_sha256':x['sha256'],'actual_sha256':got,'match':ok,'bytes':out.stat().st_size,'wall_s':round(time.monotonic()-begin,3)})
 print('SMOKE',x['stage'],x['case']['case'],'MATCH' if ok else 'MISMATCH',flush=True)
 if not ok:
  (R/'smoke_receipt.json').write_text(json.dumps(results,indent=2)+'\n')
  raise AssertionError('Smoke checkpoint mismatch; stop rather than asserting exact reference reproduction.')
(R/'smoke_receipt.json').write_text(json.dumps(results,indent=2)+'\n')
print('All',len(results),'smoke checkpoint SHA exact.')

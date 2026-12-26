"""Explicit full raw-to-table pipeline; download public raw only when requested."""
import argparse,os,subprocess,sys
from pathlib import Path
from preflight import R,env,sources,verify_manifest,BASE_STAGES
p=argparse.ArgumentParser();p.add_argument('--download-only',action='store_true');p.add_argument('--run',action='store_true');p.add_argument('--allow-env-mismatch',action='store_true');a=p.parse_args()
if not (a.download_only or a.run):p.error('choose --download-only (explicit public data retrieval) and/or --run; no implicit download')
env(a.allow_env_mismatch);verify_manifest(R,'MANIFEST_SHA256SUMS')
def run(stage,*args):
 print('RUN',stage,' '.join(args),flush=True)
 e=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
 # Keep sensitivity.py (also imported by the phase sweeps) on its sibling baseline.
 e.pop('RCA_BASE',None)
 subprocess.run([sys.executable,*args],cwd=R/stage,env=e,check=True)
def check(stage,filename):verify_manifest(R/stage,filename)
if a.download_only:
 for s in BASE_STAGES:run(s,'download.py')
 sources()
if a.run:
 sources()
 for s,h in [('rca_rank_heldout90_v1','original_aggregate.sha'),('rca_order_v1','original.sha')]:
  run(s,'campaign.py','--jobs','1')
  if s=='rca_order_v1':run(s,'paired_order.py')
  check(s,h)
 # Original paired tables.
 run('rca_rank_heldout90_v1','paired_analysis.py');check('rca_rank_heldout90_v1','paired_original.sha')
 for s,baseline in [('rca_imputation_v1','rca_rank_heldout90_v1'),('rca_order_imputation_v1','rca_order_v1')]:
  # Each imputation manifest lists source/... relative to its baseline.
  print('SOURCE',s,'relative to',baseline,flush=True)
  verify_manifest(R/s,'SOURCE_SHA256SUMS',entry_root=R/baseline)
  run(s,'sensitivity.py','1')
  run(s,'aggregate.py')
  if s=='rca_order_imputation_v1':run(s,'prefix.py')
  check(s,'original_output.sha256')
 for s in ['rca_phase_sweep90_v1','rca_phase_complete90_v1']:
  check(s,'FROZEN_SHA256SUMS');check(s,'SOURCE_SHA256SUMS');run(s,'sweep.py');run(s,'aggregate.py');check(s,'original_aggregate.sha')
 s='rca_calibration_oracle162_v1';check(s,'FROZEN_SHA256SUMS');check(s,'SOURCE_SHA256SUMS');run(s,'calibration.py');run(s,'aggregate.py');run(s,'numerical_audit.py');check(s,'original_aggregate.sha')
 print('Full pipeline complete with original expected aggregate SHA checks; see stage folders.')

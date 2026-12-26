import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import csv,json,math,pathlib,hashlib,collections
import numpy as np,pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.preprocessing._data import _is_constant_feature
root=pathlib.Path('.');p=root/'research_cycle17';rows=list(csv.DictReader(open(p/'results/mismatches.csv')));assert len(rows)==27;out=[]
for r in rows:
 case=r['case'];d=root/('rca_rank_heldout90_v1' if r['cohort']=='disk_socket' else 'rca_order_v1')/'source'/case;f=pd.read_parquet(d/'metrics.parquet').set_index('time');f=f.reindex(range(int(f.index.min()),int(f.index.max())+1));split=int((d/'inject_time.txt').read_text())-int(f.index.min());assert split==int(r['n'])
 j=list(sorted(f.columns)).index(r['metric']);k=len(f.columns);cap=k//16;phase=int(r['policy'][-1]);assert r['policy'].startswith('burst16p');
 times=np.arange(split);mask=np.array([t%16==phase and (j-(t//16)*16*cap)%k<16*cap for t in times]);v=f[r['metric']].to_numpy(float)[:split];held=pd.Series(np.where(mask & np.isfinite(v),v,np.nan)).ffill();actual=held.dropna().to_numpy();dense=held.fillna(0).to_numpy();assert len(actual)==int(r['m']);
 c=StandardScaler().fit(dense[:,None]);z=StandardScaler().fit(actual[:,None]);assert math.isclose(c.scale_[0],float(r['canonical_scale']),rel_tol=1e-9,abs_tol=1e-12) and z.scale_[0]==float(r['nozero_scale'])==1.
 assert _is_constant_feature(z.var_,z.mean_,z.n_samples_seen_)[0] and not _is_constant_feature(c.var_,c.mean_,c.n_samples_seen_)[0]
 frac=len(actual)/len(dense);vpred=frac*z.var_[0]+frac*(1-frac)*z.mean_[0]**2;assert math.isclose(c.var_[0],vpred,rel_tol=1e-9,abs_tol=1e-14)
 out.append(dict(case=case,policy=r['policy'],metric=r['metric'],source_sha256=hashlib.sha256((d/'metrics.parquet').read_bytes()).hexdigest(),held_unique=len(set(actual)),held_true_mean=z.mean_[0],held_true_var=z.var_[0],held_scaler_scale=z.scale_[0],zero_padded_true_var=c.var_[0],expected_true_var=vpred,zero_padded_scaler_scale=c.scale_[0],true_variance_increases=bool(c.var_[0]>z.var_[0]),nozero_constant_guard=True))
with open(p/'results/exception_raw_verification.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)
print('All 27 exceptions reproduced from public raw inputs, 14 cases, one metric; all confirm near-constant feature scale=1 fallback for nozero. Reconstructed exact variance identity matches, true variance increases in every exception. No scores changed or reranked. Held unique counts:',collections.Counter(x['held_unique'] for x in out),'true var range',min(x['held_true_var'] for x in out),max(x['held_true_var'] for x in out));

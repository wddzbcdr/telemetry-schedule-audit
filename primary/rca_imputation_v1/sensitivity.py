import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
import sys, json, csv, gzip, warnings, traceback, hashlib
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.preprocessing import RobustScaler, StandardScaler
from concurrent.futures import ProcessPoolExecutor, as_completed
warnings.filterwarnings('ignore')
ROOT=Path(__file__).resolve().parent
BASE=Path(os.environ.get('RCA_BASE',str(ROOT.parent/'rca_rank_heldout90_v1')))
sys.path.insert(0,str(BASE))
import campaign as old
MODES=['canonical','carry_nozero','observed_only']
SCALERS={'baro':RobustScaler,'nsigma':StandardScaler}
def score(a,b,cols,scaler,scalar=False):
    n=np.isfinite(a).sum(axis=0); m=np.isfinite(b).sum(axis=0)
    validn=n>=2; validm=m>=2
    # finite constant test on both segments, same as official for complete vectors.
    va=np.where(np.isfinite(a),a,np.nan); vb=np.where(np.isfinite(b),b,np.nan)
    ca=np.nanmin(va,axis=0)==np.nanmax(va,axis=0); cb=np.nanmin(vb,axis=0)==np.nanmax(vb,axis=0)
    reason=np.full(len(cols),'eligible',dtype=object)
    reason[cb]='constant_post'; reason[ca]='constant_normal'
    reason[~validm]='too_few_post'; reason[~validn]='too_few_normal'
    ok=np.flatnonzero(reason=='eligible')
    s=np.full(len(cols),np.nan); loc=s.copy(); scale=s.copy()
    if len(ok):
        if scalar:
            for i in ok:
                aa=va[:,i]; bb=vb[:,i]; aa=aa[np.isfinite(aa)]; bb=bb[np.isfinite(bb)]
                model=scaler().fit(aa[:,None]); s[i]=max(model.transform(bb[:,None])[:,0])
                loc[i]=(model.center_ if scaler==RobustScaler else model.mean_)[0]; scale[i]=model.scale_[0]
        else:
            model=scaler().fit(va[:,ok]); z=model.transform(vb[:,ok]); s[ok]=np.nanmax(z,axis=0)
            loc[ok]=model.center_ if scaler==RobustScaler else model.mean_; scale[ok]=model.scale_
        reason[ok[~np.isfinite(s[ok])]]='nonfinite_score'
    rank=sorted((i for i in ok if np.isfinite(s[i])),key=lambda i:s[i],reverse=True)
    return [cols[i] for i in rank],s,loc,scale,reason,n,m
def finite(x): return float(x) if np.isfinite(x) else None
def run(c):
    case=c['case']; out=ROOT/'checkpoints'/f'{case}.json.gz'
    if out.exists(): return case,'existing'
    f=pd.read_parquet(BASE/'source'/case/'metrics.parquet').set_index('time')
    start,end=int(f.index.min()),int(f.index.max()); f=f.reindex(range(start,end+1)); f.index.name='time'
    inj=c['inject_index_unix_s']-start; a=f.to_numpy(dtype=float); cols=list(f.columns)
    masks=old.masks(len(a),cols)
    keep=[i for i,x in enumerate(cols) if x not in ('time','time.1','Time')]
    cols=[cols[i] for i in keep]
    a=a[:,keep].copy(); a[:,[i for i,x in enumerate(cols) if x.endswith('_mem')]]/=1e6
    canon=json.loads((BASE/'checkpoints'/f'{case}.json').read_text())
    rows=[]; metrics=[]; parity=[]
    for p in old.POLICIES:
        obs=np.where(masks[p][:,keep]&np.isfinite(a),a,np.nan)
        carry=pd.DataFrame(obs).ffill().to_numpy()
        dense=np.nan_to_num(carry,nan=0.)
        for h in old.HORIZONS:
            stop=len(a) if h=='full' else min(len(a),inj+60)
            assert inj>=2 and stop-inj>=2
            on=np.isfinite(obs[:inj]).sum(axis=0); om=np.isfinite(obs[inj:stop]).sum(axis=0)
            for method,S in SCALERS.items():
                canonical=None
                for mode,mat in zip(MODES,[dense,carry,obs]):
                    try:
                        ranks,s,loc,scale,reason,n,m=score(mat[:inj],mat[inj:stop],cols,S)
                        vector_equal=None; scalar_used=False
                        if mode=='canonical':
                            ref=canon['ranks']['|'.join([h,p,method]) if '|'.join([h,p,method]) in canon['ranks'] else '|'.join([case,h,p,method])]['metric_ranks']
                            vector_equal=(ranks==ref)
                            if not vector_equal:
                                vector_ranks=ranks
                                ranks,s,loc,scale,reason,n,m=score(mat[:inj],mat[inj:stop],cols,S,True)
                                scalar_used=True
                                parity.append(dict(horizon=h,policy=p,method=method,vector_ranks=vector_ranks,scalar_ranks=ranks,reference=ref))
                            canonical=(s.copy(),reason.copy())
                            exact=ranks==ref
                        else: exact=None
                        comp=(on==inj)&(om==stop-inj)
                        cs,cr=canonical
                        parity_bad=int(np.sum(comp & ((reason!=cr)|(~np.isclose(s,cs,rtol=1e-10,atol=1e-12,equal_nan=True)))))
                        sr=old.services(ranks); rank=sr.index(c['root_cause_service'])+1 if c['root_cause_service'] in sr else None
                        rows.append(dict(**c,horizon=h,policy=p,method=method,mode=mode,status='ok',rank=rank,top1=rank==1,mrr=1/rank if rank else 0,eligible=len(ranks),services=len(sr),raw_keys=len(cols),empty=not bool(ranks),canonical_vector_equal=vector_equal,canonical_scalar_fallback=scalar_used,canonical_exact=exact,complete_metrics=int(comp.sum()),complete_parity_bad=parity_bad,excluded={str(k):int(v) for k,v in zip(*np.unique(reason,return_counts=True))},service_ranks=sr,metric_ranks=ranks))
                        metrics.append(dict(horizon=h,policy=p,method=method,mode=mode,cols=cols,normal_n=n.tolist(),post_n=m.tolist(),observed_normal=on.tolist(),observed_post=om.tolist(),reason=reason.tolist(),scores=[finite(x) for x in s],location=[finite(x) for x in loc],scale=[finite(x) for x in scale]))
                    except Exception as e:
                        rows.append(dict(**c,horizon=h,policy=p,method=method,mode=mode,status='failed',error=traceback.format_exc(),rank=None,top1=False,mrr=0))
    tmp=out.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(json.dumps(dict(rows=rows,metrics=metrics,parity=parity),allow_nan=False,separators=(',',':')).encode(),mtime=0)); tmp.replace(out)
    return case, sum(r['status']=='failed' for r in rows)
def synthetic():
    f=pd.DataFrame({'time':range(8),'a_cpu':[1.,3.,2.,4.,2.,4.,5.,7.],'b_mem':[2e6,3e6,4e6,5e6,3e6,4e6,5e6,6e6],'c_cpu':[1.]*8,'d_cpu':[0.,1.,2.,3.,7.,7.,7.,7.]})
    cols=list(f.columns[1:]); a=f.iloc[:,1:].to_numpy(copy=True);a[:,1]/=1e6
    results={}
    for meth,S in SCALERS.items():
        ref=old.METHODS[meth](f.copy(),inject_time=4,dataset='re2-ob')['ranks']
        r,*_=score(a[:4],a[4:],cols,S)
        assert r==ref,(r,ref)
        results[meth]={'official':ref,'modified_complete':r}
    print('synthetic',json.dumps(results),flush=True)
if __name__=='__main__':
    synthetic()
    (ROOT/'checkpoints').mkdir(exist_ok=True)
    plan=json.loads((ROOT/'case_plan.json').read_text())
    with ProcessPoolExecutor(max_workers=int(sys.argv[1]) if len(sys.argv)>1 else 4) as pool:
        jobs={pool.submit(run,c):c['case'] for c in plan}
        for job in as_completed(jobs): print(job.result(),flush=True)

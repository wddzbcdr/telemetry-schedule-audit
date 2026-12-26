"""Frozen 90-case official ranker experiment; no labels or onset in collection."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
import sys,json,ast,importlib.util,csv,argparse,hashlib
import numpy as np
import pandas as pd
from concurrent.futures import ProcessPoolExecutor,as_completed
from sklearn.preprocessing import StandardScaler
ROOT=Path(__file__).resolve().parent; SRC=ROOT/'source'; CHECK=ROOT/'checkpoints'
sys.path.insert(0,str(SRC/'wheel'))
spec=importlib.util.spec_from_file_location('official_baro',SRC/'wheel/RCAEval/e2e/baro.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
# Exact unchanged official n-sigma function extracted to avoid optional heavy algorithms imported in e2e.
from RCAEval.io.time_series import preprocess
init=SRC/'wheel/RCAEval/e2e/__init__.py'
func=next(n for n in ast.parse(init.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='nsigma')
nsenv={'StandardScaler':StandardScaler,'preprocess':preprocess}
exec(compile(ast.Module(body=[func],type_ignores=[]),str(init),'exec'),nsenv)
METHODS={'baro':module.baro,'nsigma':nsenv['nsigma']}
PLAN=json.loads((ROOT/'case_plan.json').read_text())
POLICIES=['full','rr16','hash16','balanced16','burst16p1','burst16p8']
HORIZONS=['full','short60'];BYTES=64
def services(ranks):
    return list(dict.fromkeys(x.split('_')[0].replace('-db','') for x in ranks))
def masks(n,cols):
    k=len(cols);period=16;cap=k//period;assert cap>=1
    order=np.argsort(np.array(cols),kind='stable')
    out={p:np.zeros((n,k),bool) for p in POLICIES if p!='full'}
    out['full']=np.ones((n,k),bool)
    for block in range((n+15)//16):
        start=block*16
        keys=list(order[(start*cap+np.arange(16*cap))%k])
        perm=sorted(keys,key=lambda j:hashlib.sha256(f'order-v1|{block}|{cols[j]}'.encode()).digest())
        groups={}
        for j in keys:groups.setdefault(cols[j].split('_')[0].replace('-db',''),[]).append(j)
        services=sorted(groups);off=block%len(services);services=services[off:]+services[:off]
        balanced=[]
        while groups:
          for svc in services:
            if svc in groups:
              balanced.append(groups[svc].pop(0))
              if not groups[svc]:del groups[svc]
        for p,seq in [('rr16',keys),('hash16',perm),('balanced16',balanced)]:
          assert set(seq)==set(keys) and len(seq)==len(keys)
          for t in range(start,min(n,start+16)):
            offset=(t-start)*cap;out[p][t,seq[offset:offset+cap]]=True
        for p,phase in [('burst16p1',1),('burst16p8',8)]:
          if start+phase<n:out[p][start+phase,keys]=True
    complete=n//16*16
    ref=out['rr16'][:complete].reshape(-1,16,k).sum(axis=1)
    for p in POLICIES[1:]:assert np.array_equal(out[p][:complete].reshape(-1,16,k).sum(axis=1),ref)
    for p in ['rr16','hash16','balanced16']:assert (out[p].sum(axis=1)==cap).all()
    return out
def run_case(c):
    d=SRC/c['case'];f=pd.read_parquet(d/'metrics.parquet').set_index('time')
    assert f.index.is_unique
    start,end=int(f.index.min()),int(f.index.max()); f=f.reindex(range(start,end+1)); f.index.name='time'
    inj=int((d/'inject_time.txt').read_text());assert inj==c['inject_index_unix_s']; assert start<inj<=end
    a=f.to_numpy(dtype=float);avail=np.isfinite(a);n,k=a.shape; rows=[];ranked={}
    mm=masks(n,f.columns)  # no injection or root label passed
    for p in POLICIES:
      mask=mm[p];sel=avail&mask; payload=np.where(sel,a,np.nan)
      dense=pd.DataFrame(payload,index=f.index,columns=f.columns).ffill().fillna(0).reset_index()
      for horizon in HORIZONS:
        stop=n if horizon=='full' else min(n,inj-start+60)
        mat=dense.iloc[:stop]; ss=sel[:stop]; aa=avail[:stop]; op=mask[:stop]
        for method,scorer in METHODS.items():
          status='ok';err=None;sr=[];mr=[]
          try:
            result=scorer(mat.copy(),inject_time=inj,dataset='re2-'+c['system'])
            mr=list(result['ranks']);sr=services(mr)
          except Exception as e:
            status='failed';err=f'{type(e).__name__}: {e}'
          root=c['root_cause_service'];rank=sr.index(root)+1 if root in sr else None
          row={**c,'horizon':horizon,'policy':p,'method':method,'status':status,'error':err,'source_start_unix_s':start,'source_end_unix_s':end,'eval_end_unix_s':start+stop-1,'source_keys':k,'source_cells':int(aa.sum()),'opportunities':int(op.sum()),'sent_count':int(ss.sum()),'synthetic_bytes':int(ss.sum())*BYTES,'peak_records_s':int(ss.sum(axis=1).max()),'peak_opportunities_s':int(op.sum(axis=1).max()),'ever_observed_keys':int((ss.sum(axis=0)>0).sum()),'ranked_service_count':len(sr),'root_rank':rank,'top1':rank==1,'top3':rank is not None and rank<=3,'top5':rank is not None and rank<=5,'reciprocal_rank':1/rank if rank else 0}
          rows.append(row);ranked['|'.join([c['case'],horizon,p,method])]={'service_ranks':sr,'metric_ranks':mr}
    return {'rows':rows,'ranks':ranked}
def write_case(c,result,path):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(result,indent=1,sort_keys=True,allow_nan=False)+'\n');tmp.replace(path)
def aggregate():
    rows=[];ranks={}
    for c in PLAN:
      p=CHECK/(c['case']+'.json')
      if not p.exists():continue
      data=json.loads(p.read_text());rows.extend(data['rows']);ranks.update(data['ranks'])
    assert rows
    with (ROOT/'case_results.csv').open('w') as f:
      w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (ROOT/'ranked_outputs.json').write_text(json.dumps(ranks,indent=1,sort_keys=True)+'\n')
    df=pd.DataFrame(rows); full=df[df.policy=='full'].set_index(['case','horizon','method'])
    def summarize(g):
      ref=full.loc[list(zip(g.case,g.horizon,g.method))]
      rt=ref.top1.to_numpy();gt=g.top1.to_numpy()
      re=ref.root_rank.to_numpy();ge=g.root_rank.to_numpy()
      matching=(re==ge)| (pd.isna(re)&pd.isna(ge))
      equal=[]
      for c in g.itertuples():
        equal.append(ranks['|'.join([c.case,c.horizon,c.policy,c.method])]['service_ranks']==ranks['|'.join([c.case,c.horizon,'full',c.method])]['service_ranks'])
      return {'cases':len(g),'failed':int((g.status!='ok').sum()),'reference_failed':int((ref.status!='ok').sum()),'AC1':int(g.top1.sum()),'AC3':int(g.top3.sum()),'AC5':int(g.top5.sum()),'MRR':float(g.reciprocal_rank.mean()),'sample_fraction':float(g.sent_count.sum()/g.source_cells.sum()),'opportunity_fraction':float(g.opportunities.sum()/(g.source_keys*(g.eval_end_unix_s-g.source_start_unix_s+1)).sum()),'max_peak_records_s':int(g.peak_records_s.max()),'max_peak_opportunities_s':int(g.peak_opportunities_s.max()),'full_AC1_preserved':int((rt&gt).sum()),'full_AC1_lost':int((rt&~gt).sum()),'full_AC1_gained':int((~rt&gt).sum()),'equal_root_rank':int(matching.sum()),'identical_service_ranking':int(sum(equal))}
    summary={'completed_cases':len(df.case.unique()),'planned_cases':len(PLAN),'conditions':len(df),'groups':{}}
    for key,g in df.groupby(['horizon','method','policy']):summary['groups']['|'.join(key)]=summarize(g)
    summary['system_fault_groups']={'|'.join(key):summarize(g) for key,g in df.groupby(['system','fault','horizon','method','policy'])}
    (ROOT/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print('AGGREGATE',summary['completed_cases'],summary['conditions'],flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--jobs',type=int,default=4);parser.add_argument('--aggregate-only',action='store_true');args=parser.parse_args()
    CHECK.mkdir(exist_ok=True)
    if not args.aggregate_only:
      pending=[c for c in PLAN if not (CHECK/(c['case']+'.json')).exists()]
      with ProcessPoolExecutor(max_workers=args.jobs) as ex:
        fs={ex.submit(run_case,c):c for c in pending}
        for future in as_completed(fs):
          c=fs[future]; r=future.result();p=CHECK/(c['case']+'.json');write_case(c,r,p);print('DONE',c['case'],flush=True)
    aggregate()

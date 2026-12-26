import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import sys,json,gzip,warnings,argparse
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings('ignore')
R=Path(__file__).resolve().parent
B=R.parent/'rca_rank_heldout90_v1'; O=R.parent/'rca_order_v1'
sys.path.insert(0,str(B))
import campaign as orig
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('order_campaign',O/'campaign.py');o=module_from_spec(spec);spec.loader.exec_module(o)
POLICIES=['full','rr16','burst16p1','burst16p8']
MODES=['oracle_full_pre','policy_canonical_pre','policy_nozero_pre']
def finite(a):return a[np.isfinite(a)]
def reason(a):
 v=finite(a)
 if len(v)<2:return 'too_few'
 if v.min()==v.max():return 'constant'
 return 'eligible'
def service(x):return x.split('_')[0].replace('-db','')
def safe(x):return float(x) if np.isfinite(x) else None
def fit_normal(mat):
 models=[]; reasons=[]; counts=[];means=[];scales=[]
 for v in mat.T:
  a=finite(v);r=reason(v);counts.append(len(a));reasons.append(r)
  m=StandardScaler().fit(a[:,None]) if r=='eligible' else None
  models.append(m);means.append(float(m.mean_[0]) if m is not None else None);scales.append(float(m.scale_[0]) if m is not None else None)
 # independent vectorized fit verify with same filtered columns, finite masked
 idx=[i for i,x in enumerate(reasons) if x=='eligible']
 v=StandardScaler().fit(mat[:,idx]) if idx else None
 mismatch=0
 if idx:
  for j,i in enumerate(idx):
   mismatch+=int(not (np.isclose(v.mean_[j],means[i],rtol=1e-10,atol=1e-12) and np.isclose(v.scale_[j],scales[i],rtol=1e-10,atol=1e-12)))
 return dict(models=models,reasons=reasons,counts=counts,means=means,scales=scales,vector=v,vector_indices=idx,vector_mismatch=mismatch)
def run(c):
 case=c['case'];dest=R/'checkpoints'/f'{case}.json.gz'
 if dest.exists():return case,'existing'
 b=B if c['cohort']=='disk_socket' else O
 f=pd.read_parquet(b/'source'/case/'metrics.parquet').set_index('time');assert f.index.is_unique
 start,end=int(f.index.min()),int(f.index.max());f=f.reindex(range(start,end+1));f.index.name='time'
 inj=c['inject_index_unix_s']-start;assert int((b/'source'/case/'inject_time.txt').read_text())==inj+start
 a=f.to_numpy(float);avail=np.isfinite(a);n,k=a.shape;cols0=list(f.columns);allmask=orig.masks(n,cols0)
 if c['cohort']=='cpu_delay':
  other=o.masks(n,cols0)
  for p in POLICIES:assert np.array_equal(allmask[p],other[p])
 keep=[i for i,x in enumerate(cols0) if x not in ('time','time.1','Time')]
 cols=[cols0[i] for i in keep];a=a[:,keep].copy();a[:,[i for i,x in enumerate(cols) if x.endswith('_mem')]]/=1e6
 obs={};normalfit={}
 for p in POLICIES:
  obs[p]=np.where(allmask[p][:,keep]&np.isfinite(a),a,np.nan)
  precarry=pd.DataFrame(obs[p][:inj]).ffill().to_numpy()
  normalfit[p]={'policy_canonical_pre':fit_normal(np.nan_to_num(precarry,nan=0.)),'policy_nozero_pre':fit_normal(precarry)}
 oracle=normalfit['full']['policy_canonical_pre']
 prior=json.loads((b/'checkpoints'/f'{case}.json').read_text())
 rows=[];detail=[];audits=[]
 for h in ['full','short60']:
  stop=n if h=='full' else min(n,inj+60)
  posts={p:obs[p][inj:stop] for p in POLICIES}
  post_reasons={p:[reason(v) for v in posts[p].T] for p in POLICIES}
  post_counts={p:[int(np.isfinite(v).sum()) for v in posts[p].T] for p in POLICIES}
  post_max={p:[safe(np.nanmax(v)) if np.isfinite(v).any() else None for v in posts[p].T] for p in POLICIES}
  post_maxtick={p:[int(np.nanargmax(v))+inj if np.isfinite(v).any() else None for v in posts[p].T] for p in POLICIES}
  common=[i for i in range(len(cols)) if all(post_reasons[p][i]=='eligible' and all(normalfit[p][m]['reasons'][i]=='eligible' for m in MODES[1:]) for p in POLICIES)]
  target_all=[i for i,x in enumerate(cols) if service(x)==c['root_cause_service']]
  target_common=[i for i in common if i in target_all]
  common_services=len(set(service(cols[i]) for i in common))
  audit={**c,'horizon':h,'normal_rows':inj,'post_rows':stop-inj,'source_keys':len(cols),'common_keys':len(common),'common_services':common_services,'all_target_keys':len(target_all),'common_target_keys':len(target_common),'root_common':bool(target_common),'per_policy_keys':{p:sum(post_reasons[p][i]=='eligible' and all(normalfit[p][m]['reasons'][i]=='eligible' for m in MODES[1:]) and oracle['reasons'][i]=='eligible' for i in range(len(cols))) for p in POLICIES},'vector_fit_mismatch':sum(normalfit[p][m]['vector_mismatch'] for p in POLICIES for m in MODES[1:])}
  audits.append(audit)
  # Complete metric data audit as aligned vectors; no raw source values except observed maxima/aggregate fit stats.
  detail.append({'horizon':h,'cols':cols,'common_indices':common,'target_indices':target_all,'post_counts':post_counts,'post_reasons':post_reasons,'post_max':post_max,'post_max_tick':post_maxtick,'normal_fits':{p:{m:{k:normalfit[p][m][k] for k in ['reasons','counts','means','scales','vector_mismatch']} for m in MODES[1:]} for p in POLICIES}})
  for p in POLICIES:
   same_all=sum(post_max[p][i]==post_max['full'][i] for i in common)
   same_target=sum(post_max[p][i]==post_max['full'][i] for i in target_common)
   metrics_by_mode={}
   for m in MODES:
    nf=oracle if m=='oracle_full_pre' else normalfit[p][m]
    scores=[];vector_scores=[];maxbad=0;vectorbad=0;err=None;status='ok'
    try:
     vind={i:j for j,i in enumerate(nf['vector_indices'])}
     for i in common:
      post=finite(posts[p][:,i]);assert len(post)>=2
      model=nf['models'][i];score=float(max(model.transform(post[:,None])[:,0]))
      expected=(post_max[p][i]-float(model.mean_[0]))/float(model.scale_[0])
      maxbad+=int(not np.isclose(score,expected,rtol=1e-10,atol=1e-12))
      j=vind[i];vec=(post_max[p][i]-nf['vector'].mean_[j])/nf['vector'].scale_[j]
      vectorbad+=int(not np.isclose(score,vec,rtol=1e-10,atol=1e-12))
      scores.append(score);vector_scores.append(float(vec))
     ri=sorted(range(len(common)),key=lambda j:scores[j],reverse=True)
     vr=sorted(range(len(common)),key=lambda j:vector_scores[j],reverse=True)
     ranks=[cols[common[j]] for j in ri];sr=orig.services(ranks)
     root=c['root_cause_service'];rank=sr.index(root)+1 if root in sr else None
     vector_rank_equal=ri==vr;vector_service_equal=sr==orig.services([cols[common[j]] for j in vr])
    except Exception as e:
     status='failed';err=type(e).__name__+': '+str(e);rank=None;ranks=[];sr=[];vector_rank_equal=False;vector_service_equal=False
    prior_ranks=prior['ranks']['|'.join([case,h,p,'nsigma'])]['service_ranks']
    prior_rank=prior_ranks.index(c['root_cause_service'])+1 if c['root_cause_service'] in prior_ranks else None
    row={**audit,'policy':p,'mode':m,'status':status,'error':err,'rank':rank,'mrr':1/rank if rank else 0,'top1':rank==1,'prior_unrestricted_canonical_rank':prior_rank,'post_max_equal_full':same_all,'target_post_max_equal_full':same_target,'selected':int((allmask[p][:stop]&avail[:stop]).sum()),'opportunities':int(allmask[p][:stop].sum()),'peak':int((allmask[p][:stop]&avail[:stop]).sum(1).max()),'scalar_max_mismatch':maxbad,'vector_score_mismatch':vectorbad,'vector_rank_equal':vector_rank_equal,'vector_service_equal':vector_service_equal,'metric_ranks':ranks,'service_ranks':sr,'scores':scores,'vector_scores':vector_scores}
    rows.append(row);metrics_by_mode[m]=row
   if p=='full':
    aa,bb=metrics_by_mode[MODES[0]],metrics_by_mode[MODES[1]]
    assert aa['status']==bb['status'] and aa['scores']==bb['scores'] and aa['metric_ranks']==bb['metric_ranks'] and aa['service_ranks']==bb['service_ranks']
 assert len(rows)==24
 temp=dest.with_suffix('.tmp');temp.write_bytes(gzip.compress(json.dumps(dict(rows=rows,detail=detail,audit=audits),allow_nan=False,separators=(',',':')).encode(),mtime=0));temp.replace(dest)
 return case,sum(x['status']!='ok' for x in rows),sum(x['scalar_max_mismatch'] for x in rows),sum(not x['vector_service_equal'] for x in rows)
def unit():
 a=np.array([[1,2,0],[3,np.nan,0],[2,4,0],[4,6,0]],float);b=np.array([[3,4,0],[7,np.nan,1],[5,9,0]],float)
 nf=fit_normal(a)
 assert nf['reasons']==['eligible','eligible','constant'] and nf['vector_mismatch']==0
 for i in [0,1]:
  v=finite(b[:,i]);s=max(nf['models'][i].transform(v[:,None])[:,0]);assert np.isclose(s,(max(v)-nf['means'][i])/nf['scales'][i])
 # exact complete normal & actual post identity to official reference on complete eligible columns
 f=pd.DataFrame({'time':range(7),'a_cpu':[1,3,2,4,3,7,5],'b_mem':[2e6,3e6,4e6,6e6,4e6,9e6,6e6]})
 pre=f.iloc[:4,1:].to_numpy(float);post=f.iloc[4:,1:].to_numpy(float);pre[:,1]/=1e6;post[:,1]/=1e6
 nf=fit_normal(pre);scores=[max(nf['models'][i].transform(post[:,i,None])[:,0]) for i in range(2)]
 rr=[f.columns[1:][i] for i in sorted(range(2),key=lambda i:scores[i],reverse=True)]
 assert rr==orig.METHODS['nsigma'](f.copy(),inject_time=4,dataset='re2-ob')['ranks']
 print('synthetic scalar/max/vector/official complete parity passed',rr,flush=True)
if __name__=='__main__':
 pa=argparse.ArgumentParser();pa.add_argument('--unit-only',action='store_true');args=pa.parse_args();unit()
 if not args.unit_only:
  (R/'checkpoints').mkdir(exist_ok=True)
  for c in json.loads((R/'case_plan.json').read_text()):print(run(c),flush=True)

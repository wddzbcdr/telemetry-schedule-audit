import os
for x in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[x]='1'
from pathlib import Path
import sys, json, gzip, traceback, warnings, argparse
import numpy as np, pandas as pd
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings('ignore')
R=Path(__file__).resolve().parent
B=R.parent/'rca_rank_heldout90_v1'
S=R.parent/'rca_imputation_v1'
PREVIOUS=R.parent/'rca_phase_sweep90_v1'
sys.path.insert(0,str(S))
from sensitivity import score,old
PHASES=range(16)
MODES=['canonical','carry_nozero','observed_only']
def phase_masks(n,cols):
 k=len(cols);cap=k//16;assert cap>=1
 order=np.argsort(np.asarray(cols),kind='stable');t=np.arange(n);block=t//16;loc=t%16
 out={'full':np.ones((n,k),dtype=bool)}
 for r in PHASES:
  rr=np.zeros((n,k),bool);orig=(loc-r)%16
  idx=order[((block*16+orig)[:,None]*cap+np.arange(cap))%k];rr[t[:,None],idx]=True
  burst=np.zeros((n,k),bool);bt=t[loc==r];bd=bt//16
  idx=order[(bd[:,None]*16*cap+np.arange(16*cap))%k];burst[bt[:,None],idx]=True
  out[f'rr16r{r}']=rr;out[f'burst16p{r}']=burst
 for r in PHASES:
  assert np.all(out[f'rr16r{r}'].sum(1)==cap)
  assert np.all(out[f'burst16p{r}'].sum(1)==np.where(loc==r,16*cap,0))
 complete=n//16*16
 ref=out['rr16r0'][:complete].reshape(-1,16,k).sum(1)
 for name,mask in out.items():
  if name!='full':assert np.array_equal(ref,mask[:complete].reshape(-1,16,k).sum(1))
 return out
def rank_result(mat,inj,stop,cols):
 return score(mat[:inj],mat[inj:stop],cols,StandardScaler)
def run(c):
 case=c['case']; dest=R/'checkpoints'/f'{case}.json.gz'
 if dest.exists():return 'existing '+case
 f=pd.read_parquet(B/'source'/case/'metrics.parquet').set_index('time')
 assert f.index.is_unique
 start,end=int(f.index.min()),int(f.index.max());f=f.reindex(range(start,end+1));f.index.name='time'
 inj=c['inject_index_unix_s']-start;assert int((B/'source'/case/'inject_time.txt').read_text())==inj+start
 a=f.to_numpy(dtype=float);source_avail=np.isfinite(a);n,k=a.shape
 allcols=list(f.columns);masks=phase_masks(n,allcols);orig=old.masks(n,allcols)
 known={'full':'full','rr16r0':'rr16','burst16p1':'burst16p1','burst16p8':'burst16p8'}
 for pn,prev in known.items():assert np.array_equal(masks[pn],orig[prev])
 keep=[i for i,x in enumerate(allcols) if x not in ('time','time.1','Time')]
 cols=[allcols[i] for i in keep];a=a[:,keep].copy();a[:,[i for i,x in enumerate(cols) if x.endswith('_mem')]]/=1e6
 prior=json.loads((B/'checkpoints'/f'{case}.json').read_text())
 fullgrid=json.loads(gzip.decompress((PREVIOUS/'checkpoints'/f'{case}.json.gz').read_bytes()))
 oldrows={(x['policy'],x['horizon'],x['mode']):x for x in fullgrid};assert len(oldrows)==198
 rows=[]
 for p,mask in masks.items():
  family='full' if p=='full' else ('rr' if p.startswith('rr') else 'burst')
  phase=None if family=='full' else int(p.split('r')[-1] if family=='rr' else p.split('p')[-1])
  actual=source_avail&mask
  obs=np.where(mask[:,keep]&np.isfinite(a),a,np.nan);carry=pd.DataFrame(obs).ffill().to_numpy();dense=np.nan_to_num(carry,nan=0.)
  for h in ['full','short60']:
   original_stop=n if h=='full' else min(n,inj+60)
   stop=original_stop//16*16;nn=stop
   if family!='full':
    assert np.array_equal(mask[:nn].reshape(-1,16,k).sum(1),masks['rr16r0'][:nn].reshape(-1,16,k).sum(1))
    assert int(mask[:nn].sum())==int(masks['rr16r0'][:nn].sum())
   counts=dict(original_stop=original_stop,trimmed_stop=stop,trimmed_ticks=original_stop-stop,post_ticks=stop-inj,source_cells=int(source_avail[:stop].sum()),opportunities=int(mask[:stop].sum()),observed=int(actual[:stop].sum()),peak_opportunities=int(mask[:stop].sum(1).max()),peak_observed=int(actual[:stop].sum(1).max()),complete_blocks=nn//16,tail_ticks=stop-nn,tail_opportunities=int(mask[nn:stop].sum()),tail_observed=int(actual[nn:stop].sum()))
   for mode,mat in zip(MODES,[dense,carry,obs]):
    status='ok';err=None;ranks=[];sr=[];exclusions={};rank=None;parity=None;scalar=False;vector_equal=None;vector_ranks=None;same_endpoint_parity=None
    prev=oldrows[(p,h,mode)]
    try:
     if inj<2 or stop-inj<2:raise ValueError('insufficient pre/post rows after complete block cutoff')
     ranks,s,loc,scale,reason,normal_n,post_n=rank_result(mat,inj,stop,cols)
     if mode=='canonical' and p in known and stop==original_stop:
      ref=prior['ranks']['|'.join([case,h,known[p],'nsigma'])]
      vector_equal=ranks==ref['metric_ranks']
      if not vector_equal:
       vector_ranks=ranks;scalar=True
       ranks,s,loc,scale,reason,normal_n,post_n=score(mat[:inj],mat[inj:stop],cols,StandardScaler,True)
      parity=ranks==ref['metric_ranks'] and old.services(ranks)==ref['service_ranks']
      if not parity:raise AssertionError('canonical parity failed')
     exclusions={str(x):int(y) for x,y in zip(*np.unique(reason,return_counts=True))}
     sr=old.services(ranks);root=c['root_cause_service'];rank=sr.index(root)+1 if root in sr else None
     if stop==original_stop:
      same_endpoint_parity=ranks==prev['metric_ranks'] and sr==prev['service_ranks'] and rank==prev['root_rank'] and counts['opportunities']==prev['opportunities'] and counts['observed']==prev['observed']
      if not same_endpoint_parity:raise AssertionError('same endpoint parity failed')
    except Exception as e:status='failed';err=type(e).__name__+': '+str(e)
    rows.append({**c,**counts,'horizon':h,'policy':p,'family':family,'phase':phase,'mode':mode,'status':status,'error':err,'root_rank':rank,'top1':rank==1,'mrr':1/rank if rank else 0,'eligible':len(ranks),'exclusions':exclusions,'metric_ranks':ranks,'service_ranks':sr,'parity':parity,'vector_equal':vector_equal,'scalar_fallback':scalar,'vector_ranks_if_mismatch':vector_ranks,'same_endpoint_parity':same_endpoint_parity,'original_root_rank':prev['root_rank'],'original_top1':prev['top1'],'original_mrr':prev['mrr'],'original_observed':prev['observed'],'original_opportunities':prev['opportunities'],'original_status':prev['status']})
 assert len(rows)==198
 tmp=dest.with_suffix('.tmp');tmp.write_bytes(gzip.compress(json.dumps(rows,separators=(',',':'),allow_nan=False).encode(),mtime=0));tmp.replace(dest)
 return case,sum(x['status']!='ok' for x in rows),sum(x['parity'] is True for x in rows)
def unit():
 for n,k in [(32,32),(35,77),(70,374),(15,33),(37,33)]:
  cols=[f'm{k-i}' for i in range(k)]
  masks=phase_masks(n,cols)
  prev=old.masks(n,cols)
  for p,q in [('full','full'),('rr16r0','rr16'),('burst16p1','burst16p1'),('burst16p8','burst16p8')]:assert np.array_equal(masks[p],prev[q])
  # each block rotation equal original shifted exact masks, including incomplete truncated prefix
  full_masks=phase_masks(((n+15)//16)*16,cols)
  for r in PHASES:
   rr=full_masks[f'rr16r{r}'].reshape(-1,16,k)
   base=full_masks['rr16r0'].reshape(-1,16,k)
   assert np.array_equal(rr,np.roll(base,r,axis=1))
   assert np.array_equal(masks[f'rr16r{r}'],full_masks[f'rr16r{r}'][:n])
 f=pd.DataFrame({'time':range(8),'a_cpu':[1.,3.,2.,4.,2.,4.,5.,7.],'b_mem':[2e6,3e6,4e6,5e6,3e6,4e6,5e6,6e6],'c_cpu':[1.]*8,'d_cpu':[0.,1.,2.,3.,7.,7.,7.,7.]})
 a=f.iloc[:,1:].to_numpy(copy=True);a[:,1]/=1e6;ref=old.METHODS['nsigma'](f.copy(),inject_time=4,dataset='re2-ob')['ranks']
 for mat in [a,np.nan_to_num(pd.DataFrame(a).ffill().to_numpy(),nan=0.),pd.DataFrame(a).ffill().to_numpy()]:
  ranks,*_=rank_result(mat,4,8,list(f.columns[1:]));assert ranks==ref
 print('unit parity and rotating/intersection masks passed',json.dumps({'official':ref,'phases':list(PHASES),'cases':5}))
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--unit-only',action='store_true');parser.add_argument('--one',action='store_true');args=parser.parse_args()
 unit()
 if not args.unit_only:
  (R/'checkpoints').mkdir(exist_ok=True)
  plan=json.loads((R/'case_plan.json').read_text())
  if args.one:plan=plan[:1]
  for c in plan:print(run(c),flush=True)

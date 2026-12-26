from pathlib import Path
import gzip,json,collections
import numpy as np,pandas as pd
R=Path(__file__).resolve().parent
plan=json.loads((R/'case_plan.json').read_text());rows=[]
for c in plan:
 p=R/'checkpoints'/f"{c['case']}.json.gz"
 if not p.exists():raise RuntimeError('Missing '+c['case'])
 j=json.loads(gzip.decompress(p.read_bytes()));assert len(j)==198
 rows+=j
assert len(rows)==17820;assert len({(x['case'],x['policy'],x['mode'],x['horizon']) for x in rows})==len(rows)
d=pd.DataFrame(rows)
audit={'cases':d.case.nunique(),'conditions':len(d),'failed':int((d.status!='ok').sum()),'canonical_parity_expected':int(((d['mode']=='canonical')&d.policy.isin(['full','rr16r0','burst16p1','burst16p8'])&(d.trimmed_ticks==0)).sum()),'unchanged_endpoint_expected':int((d.trimmed_ticks==0).sum()),'unchanged_endpoint_passed':int((d.same_endpoint_parity==True).sum()),'canonical_parity_passed':int((d.parity==True).sum()),'canonical_vector_passed':int((d.vector_equal==True).sum()),'scalar_fallbacks':int(d.scalar_fallback.sum()),'canonical_parity_failed':int((d.parity==False).sum()),'nonrankable':int(d.root_rank.isna().sum())}
(R/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
assert audit['canonical_parity_passed']==audit['canonical_parity_expected'];assert audit['unchanged_endpoint_expected']==audit['unchanged_endpoint_passed']
# Exact opportunities equality per case/horizon among all reduced masks and all representations
assert d[d.family!='full'].groupby(['case','horizon']).opportunities.nunique().max()==1
# preserve all result rows sans large rank vectors (checkpoint archives retain complete ranks)
d.drop(columns=['metric_ranks','service_ranks','vector_ranks_if_mismatch']).to_csv(R/'case_results.csv',index=False)
groups=[]
for stratum,z in [('all',d),*[(s+'_'+f,g) for (s,f),g in d.groupby(['system','fault'])]]:
 for (h,mode,pol),g in z.groupby(['horizon','mode','policy']):
  ref=z[(z.horizon==h)&(z['mode']==mode)&(z.policy=='full')].set_index('case').loc[g.case]
  same=ref.top1.to_numpy();here=g.top1.to_numpy();ranks=ref.mrr.to_numpy();cur=g.mrr.to_numpy()
  groups.append(dict(stratum=stratum,horizon=h,mode=mode,policy=pol,family=g.family.iloc[0],phase=g.phase.iloc[0],n=len(g),AC1=int(here.sum()),MRR=float(cur.mean()),rankable=int(g.root_rank.notna().sum()),failed=int((g.status!='ok').sum()),mean_eligible=float(g.eligible.mean()),retained=int((same&here).sum()),lost=int((same&~here).sum()),gained=int((~same&here).sum()),delta_AC1=int(here.sum()-same.sum()),delta_MRR=float(np.mean(cur-ranks)),root_rank_worse=int((cur<ranks).sum()),root_rank_better=int((cur>ranks).sum()),opportunities=int(g.opportunities.sum()),observed=int(g.observed.sum()),peak_observed=int(g.peak_observed.max()),peak_opportunities=int(g.peak_opportunities.max()),tail_opportunities=int(g.tail_opportunities.sum()),tail_observed=int(g.tail_observed.sum())))
summary=pd.DataFrame(groups);summary.to_csv(R/'phase_summary.csv',index=False)
pairs=[]
for stratum,z in [('all',d),*[(s+'_'+f,g) for (s,f),g in d.groupby(['system','fault'])]]:
 for (h,m),g in z.groupby(['horizon','mode']):
  for p in range(16):
   b=g[g.policy==f'burst16p{p}'].set_index('case')
   for kind,q in [('same_rotation',p),('fixed_rr0',0)]:
    rr=g[g.policy==f'rr16r{q}'].set_index('case').loc[b.index]
    a=rr.top1.to_numpy();r=b.top1.to_numpy();u=rr.mrr.to_numpy();v=b.mrr.to_numpy()
    pairs.append(dict(stratum=stratum,horizon=h,mode=m,kind=kind,phase=p,n=len(rr),rr_AC1=int(a.sum()),burst_AC1=int(r.sum()),delta_AC1=int(a.sum()-r.sum()),delta_MRR=float(np.mean(u-v)),rr_burst_both_correct=int((a&r).sum()),rr_lost=int((~a&r).sum()),rr_gained=int((a&~r).sum()),rr_root_worse=int((u<v).sum()),rr_root_better=int((u>v).sum()),rr_observed=int(rr.observed.sum()),burst_observed=int(b.observed.sum()),rr_opportunities=int(rr.opportunities.sum()),burst_opportunities=int(b.opportunities.sum())))
pairs=pd.DataFrame(pairs);pairs.to_csv(R/'paired_phases.csv',index=False)
def ranges(g,cols):
 out={}
 for c in cols:
  out.update({c+'_min':float(g[c].min()),c+'_max':float(g[c].max()),c+'_mean':float(g[c].mean()),c+'_range':float(g[c].max()-g[c].min())})
 return out
ps=[]
for k,g in summary[summary.family!='full'].groupby(['stratum','horizon','mode','family']):
 assert len(g)==16
 ps.append(dict(zip(['stratum','horizon','mode','family'],k),**ranges(g,['AC1','MRR','delta_AC1','delta_MRR','rankable','observed','opportunities'])))
pd.DataFrame(ps).to_csv(R/'phase_ranges.csv',index=False)
pr=[]
for k,g in pairs.groupby(['stratum','horizon','mode','kind']):
 assert len(g)==16
 pr.append(dict(zip(['stratum','horizon','mode','kind'],k),**ranges(g,['delta_AC1','delta_MRR','rr_lost','rr_gained','rr_observed','burst_observed'])))
pr=pd.DataFrame(pr);pr.to_csv(R/'paired_phase_ranges.csv',index=False)
# Case-level stability across all phase rotations, not independent outcomes
case=[]
for k,g in d[d.family!='full'].groupby(['case','system','fault','horizon','mode','family']):
 assert len(g)==16
 case.append(dict(zip(['case','system','fault','horizon','mode','family'],k),phase_correct=int(g.top1.sum()),phase_rankable=int(g.root_rank.notna().sum()),**ranges(g,['mrr','observed','eligible'])))
pd.DataFrame(case).to_csv(R/'case_phase_stability.csv',index=False)
print(json.dumps(audit))
print(pr[pr.stratum=='all'][['horizon','mode','kind','delta_AC1_min','delta_AC1_max','delta_AC1_mean','delta_MRR_min','delta_MRR_max','delta_MRR_mean']].to_string(index=False))

# Paired effect of truncation for every case, condition, horizon and representation
t=d.copy();t['delta_top1']=t.top1.astype(int)-t.original_top1.astype(int);t['delta_mrr']=t.mrr-t.original_mrr;t['delta_observed']=t.observed-t.original_observed;t['delta_opportunities']=t.opportunities-t.original_opportunities
t['rank_changed']=~((t.root_rank==t.original_root_rank)|(t.root_rank.isna()&t.original_root_rank.isna()))
fields=['case','system','fault','horizon','policy','family','phase','mode','original_stop','trimmed_stop','trimmed_ticks','post_ticks','original_status','status','original_root_rank','root_rank','original_top1','top1','delta_top1','original_mrr','mrr','delta_mrr','original_observed','observed','delta_observed','original_opportunities','opportunities','delta_opportunities','rank_changed']
t[fields].to_csv(R/'endpoint_paired.csv',index=False)
ep=[]
for stratum,z in [('all',t),*[(s+'_'+f,g) for (s,f),g in t.groupby(['system','fault'])]]:
 for k,g in z.groupby(['horizon','mode','policy']):
  ep.append(dict(stratum=stratum,**dict(zip(['horizon','mode','policy'],k)),n=len(g),trimmed_cases=int((g.trimmed_ticks>0).sum()),trim_min=int(g.trimmed_ticks.min()),trim_max=int(g.trimmed_ticks.max()),trim_mean=float(g.trimmed_ticks.mean()),post_min=int(g.post_ticks.min()),post_max=int(g.post_ticks.max()),delta_AC1=int(g.delta_top1.sum()),delta_MRR=float(g.delta_mrr.mean()),rank_changed=int(g.rank_changed.sum()),rank_improved=int((g.delta_mrr>0).sum()),rank_worsened=int((g.delta_mrr<0).sum()),delta_observed=int(g.delta_observed.sum()),delta_opportunities=int(g.delta_opportunities.sum()),insufficient_count=int((g.post_ticks<2).sum())))
pd.DataFrame(ep).to_csv(R/'endpoint_summary.csv',index=False)
print('endpoint trim:',t.groupby('horizon').agg(trim_min=('trimmed_ticks','min'),trim_max=('trimmed_ticks','max'),post_min=('post_ticks','min'),post_max=('post_ticks','max')).to_string())

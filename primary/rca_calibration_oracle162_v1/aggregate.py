from pathlib import Path
import gzip,json,collections
import pandas as pd,numpy as np
R=Path(__file__).resolve().parent
plan=json.loads((R/'case_plan.json').read_text());rows=[];aud=[]
for c in plan:
 p=R/'checkpoints'/f"{c['case']}.json.gz"
 if not p.exists():raise RuntimeError('missing '+c['case'])
 j=json.loads(gzip.decompress(p.read_bytes()));assert len(j['rows'])==24 and len(j['audit'])==2
 rows+=j['rows'];aud+=j['audit']
assert len(rows)==3888 and len(aud)==324
d=pd.DataFrame(rows);a=pd.DataFrame(aud)
assert d.groupby(['case','horizon']).common_keys.nunique().max()==1
assert d.groupby(['case','horizon']).common_target_keys.nunique().max()==1
assert d.groupby(['case','horizon','policy']).selected.nunique().max()==1
audit={'cases':d.case.nunique(),'conditions':len(d),'failed':int((d.status!='ok').sum()),'root_unranked':int(d['rank'].isna().sum()),'case_horizons':len(a),'root_common_absent_case_horizons':int((~a.root_common).sum()),'empty_common_case_horizons':int((a.common_keys==0).sum()),'full_A_B_exact_checks':int(len(d[(d.policy=='full')&(d['mode']=='oracle_full_pre')])),'scalar_max_identity_mismatches':int(d.scalar_max_mismatch.sum()),'vector_score_mismatches':int(d.vector_score_mismatch.sum()),'vector_rank_nonexact_conditions':int((~d.vector_rank_equal).sum()),'vector_service_nonexact_conditions':int((~d.vector_service_equal).sum()),'vector_fit_mismatch_case_normal_sets':int(a.drop_duplicates('case').vector_fit_mismatch.sum())}
(R/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
a.to_csv(R/'catalog_attrition.csv',index=False)
d.drop(columns=['scores','vector_scores','metric_ranks','service_ranks']).to_csv(R/'case_results.csv',index=False)
cat=[]
for k,g in a.groupby(['cohort','horizon']):
 cat.append(dict(zip(['cohort','horizon'],k),cases=len(g),empty=int((g.common_keys==0).sum()),root_common=int(g.root_common.sum()),median_common_keys=float(g.common_keys.median()),median_source_keys=float(g.source_keys.median()),global_retained_fraction=float(g.common_keys.sum()/g.source_keys.sum()),mean_target_keys=float(g.common_target_keys.mean()),all_target_keys=int(g.all_target_keys.sum()),included_target_keys=int(g.common_target_keys.sum())))
pd.DataFrame(cat).to_csv(R/'catalog_summary.csv',index=False)
summ=[];pairs=[];within=[]
for scope,z in [('all',d),*[(c,g) for c,g in d.groupby('cohort')],*[(c+'_'+s+'_'+f,g) for (c,s,f),g in d.groupby(['cohort','system','fault'])]]:
 for (h,p,m),g in z.groupby(['horizon','policy','mode']):
  summ.append(dict(scope=scope,horizon=h,policy=p,mode=m,n=len(g),AC1=int(g.top1.sum()),MRR=float(g.mrr.mean()),root_common=int(g.root_common.sum()),root_rankable=int(g['rank'].notna().sum()),failed=int((g.status!='ok').sum()),common_keys_median=float(g.common_keys.median()),post_max_equal_full_fraction=float(g.post_max_equal_full.sum()/g.common_keys.sum()) if g.common_keys.sum() else None,target_post_max_equal_full_fraction=float(g.target_post_max_equal_full.sum()/g.common_target_keys.sum()) if g.common_target_keys.sum() else None,selected=int(g.selected.sum()),opportunities=int(g.opportunities.sum()),peak=int(g.peak.max())))
 for (h,m),g in z.groupby(['horizon','mode']):
  rr=g[g.policy=='rr16'].set_index('case')
  for p in ['full','burst16p1','burst16p8']:
   o=g[g.policy==p].set_index('case').loc[rr.index]
   x=rr.top1.to_numpy();y=o.top1.to_numpy();a1=rr.mrr.to_numpy();a2=o.mrr.to_numpy()
   pairs.append(dict(scope=scope,horizon=h,mode=m,comparison='rr16_vs_'+p,n=len(rr),delta_AC1=int(x.sum()-y.sum()),delta_MRR=float(np.mean(a1-a2)),rr_lost=int((~x&y).sum()),rr_gained=int((x&~y).sum()),rr_root_rank_worse=int((a1<a2).sum()),rr_root_rank_better=int((a1>a2).sum())))
 for (h,p),g in z.groupby(['horizon','policy']):
  ref=g[g['mode']=='oracle_full_pre'].set_index('case')
  for m in ['policy_canonical_pre','policy_nozero_pre']:
   q=g[g['mode']==m].set_index('case').loc[ref.index];x=q.top1.to_numpy();y=ref.top1.to_numpy();a1=q.mrr.to_numpy();a2=ref.mrr.to_numpy()
   within.append(dict(scope=scope,horizon=h,policy=p,mode=m,n=len(q),delta_AC1=int(x.sum()-y.sum()),delta_MRR=float(np.mean(a1-a2)),calibration_lost=int((~x&y).sum()),calibration_gained=int((x&~y).sum()),rank_worse=int((a1<a2).sum()),rank_better=int((a1>a2).sum()),rank_equal=int((a1==a2).sum())))
s=pd.DataFrame(summ);s.to_csv(R/'summary.csv',index=False)
p=pd.DataFrame(pairs);p.to_csv(R/'between_masks.csv',index=False)
w=pd.DataFrame(within);w.to_csv(R/'within_mask_calibration.csv',index=False)
print(json.dumps(audit));print(pd.DataFrame(cat).to_string(index=False))
print(s[s.scope=='all'][['horizon','policy','mode','AC1','MRR','root_rankable','post_max_equal_full_fraction','target_post_max_equal_full_fraction']].to_string(index=False))
print(p[p.scope=='all'].to_string(index=False))

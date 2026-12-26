import csv,gzip,json,pathlib,collections,hashlib,sys
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);files=sorted(root.glob('checkpoints/*.json.gz'));assert len(files)==162
counts=collections.Counter();scores=collections.Counter();counters=collections.Counter();all_rows=[];cov=[]
def svc(m):return m.split('_')[0].replace('-db','')
def sr(r):return list(dict.fromkeys(svc(m) for m in r))
def validate(r,metrics,level):
 ss=sr(metrics);root=r['root_cause_service'];rank=ss.index(root)+1 if root in ss else None
 prefix='' if level=='unrestricted' else level+'_'
 assert rank==r[prefix+'root_rank'];assert len(ss)==r[prefix+'ranked_services'];assert len(metrics)==r[prefix+'eligible'];assert r[prefix+'top1']==(rank==1);assert r[prefix+'mrr']==(1/rank if rank else 0)
 assert rank is not None
 counters['rank_support_checks']+=6
 return rank
for p in files:
 j=json.load(gzip.open(p,'rt'));rr=j['rows'];rs=j['ranks'];cc=j['coverage'];assert len(rr)==len(rs)==(32 if rr[0]['cohort']=='disk_socket' else 40);assert len(cc)*4==len(rr)
 for r in rr:
  pol,h,state,mode=[r[k] for k in ('policy','horizon','state','mode')];key='|'.join([pol,h,state,mode]);order=rs[key];assert len(order)==len(set(order));assert r['status']=='ok'
  within=set.intersection(*(set(rs['|'.join([pol,h,s,m])]) for s in ('cold','warm') for m in ('canonical','carry_nozero')))
  across=set.intersection(*(set(v) for k,v in rs.items() if k.split('|')[1]==h))
  levels={'unrestricted':order,'within_common':[x for x in order if x in within],'all_common':[x for x in order if x in across]}
  for l,v in levels.items():
   rank=validate(r,v,l);counts[r['cohort'],pol,h,state,mode,l]+=1;scores[r['cohort'],pol,h,state,mode,l]+=(rank==1)
  all_rows.append(r)
 for x in cc:
  for label in ('pre_roll_actual','scored_actual','post_actual'):assert x[label]>=0
  assert x['pre_roll_actual']<=x['pre_roll_opportunities'] and x['scored_actual']<=x['scored_opportunities'];cov.append(x)
assert len(all_rows)==5760 and len(cov)==1440 and len({r['case'] for r in all_rows})==162
assert sum(x['different_post_cells']>0 for x in cov)==44 and sum(x['different_post_zero_filled_cells']>0 for x in cov)==36
# cross-policy rows in table verify independently against direct checkpoint metric ranks
comparisons=[]
for cohort,pa,pb,n in [('disk_socket','rr16','burst16p1',90),('cpu_delay','rr16','burst16p1',72),('cpu_delay','balanced16','rr16',72)]:
 for horizon in ('full','short60'):
  for state in ('cold','warm'):
   for level in ('all_common','unrestricted'):
    a=(cohort,pa,horizon,state,'canonical',level);b=(cohort,pb,horizon,state,'canonical',level);assert counts[a]==counts[b]==n
    comparisons.append(dict(cohort=cohort,a=pa,b=pb,horizon=horizon,state=state,eligibility=level,n=n,AC1_a=scores[a],AC1_b=scores[b]))
refs=list(csv.DictReader(open(root/'paired_policy_summary.csv')))
for r in comparisons:
 v=next(x for x in refs if x['scope']==r['cohort'] and x['a_policy']==r['a'] and x['b_policy']==r['b'] and x['horizon']==r['horizon'] and x['state']==r['state'] and x['mode']=='canonical' and x['eligibility']==('all_common_' if r['eligibility']=='all_common' else 'unrestricted'))
 assert r['n']==int(v['n']) and r['AC1_a']==int(v['a_AC1']) and r['AC1_b']==int(v['b_AC1'])
with open(out/'warm_independent_comparisons.csv','w',newline='') as f:w=csv.DictWriter(f,fieldnames=comparisons[0].keys());w.writeheader();w.writerows(comparisons)
print('Direct metric-order reconstruction:',len(files),'cases,',len(all_rows),'conditions, each unrestricted/within/cross common root rank verified;',counters['rank_support_checks'],'rank/support assertions,',len(comparisons),'reported contrasts match, post representation distinct cell counts 44 and 36. No raw full source rerun claimed by this verifier.')

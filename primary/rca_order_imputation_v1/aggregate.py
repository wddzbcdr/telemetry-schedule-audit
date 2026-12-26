import gzip,json,collections,csv,itertools,hashlib
from pathlib import Path
R=Path(__file__).parent; plan=json.loads((R/'case_plan.json').read_text())
allr=[]; metricrows=0; mismatch=[]
for c in plan:
    p=R/'checkpoints'/f'{c["case"]}.json.gz'
    if not p.exists(): raise RuntimeError(f'missing {p}')
    j=json.loads(gzip.decompress(p.read_bytes())); r=j['rows']; assert len(r)==72,(c,len(r))
    allr+=r; metricrows+=sum(len(x['cols']) for x in j['metrics'])
    mismatch.extend((c['case'],x) for x in j['parity'])
assert len(allr)==5184
def dump_csv(name,rows):
    fields=sorted(set().union(*(x.keys() for x in rows)))
    with (R/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
simple=[{k:(json.dumps(v,sort_keys=True) if isinstance(v,dict) else v) for k,v in x.items() if k not in ('service_ranks','metric_ranks')} for x in allr]
dump_csv('case_results.csv',simple)
groups=collections.defaultdict(list)
for x in allr:
    for stratum in ['all',x['system']+'_'+x['fault']]:
        groups[(stratum,x['horizon'],x['method'],x['policy'],x['mode'])].append(x)
summ=[]
for (s,h,m,p,v),z in sorted(groups.items()):
    ex=collections.Counter()
    for x in z: ex.update(x.get('excluded',{}))
    summ.append(dict(stratum=s,horizon=h,method=m,policy=p,mode=v,n=len(z),AC1=sum(x['top1'] for x in z),MRR=sum(x['mrr'] for x in z)/len(z),failed=sum(x['status']!='ok' for x in z),empty=sum(x.get('empty',False) for x in z),target_absent=sum(x['rank'] is None for x in z),mean_eligible=sum(x.get('eligible',0) for x in z)/len(z),mean_services=sum(x.get('services',0) for x in z)/len(z),exclusions=json.dumps(ex,sort_keys=True)))
dump_csv('summary.csv',summ)
pairs=[]
for (s,h,m,p,v),z in sorted(groups.items()):
    comparisons=[]
    if v!='canonical': comparisons.append((p,'canonical','imputation'))
    if p!='full': comparisons.append(('full',v,'vs_full'))
    if p in ('hash16','balanced16','burst16p1','burst16p8'): comparisons.append(('rr16',v,'vs_sorted_rr'))
    if p.startswith('rr'):
        for other in ([f'burst4p1',f'burst4p2'] if p=='rr4' else [f'burst16p1',f'burst16p8']): comparisons.append((other,v,'matched'))
    for p2,v2,kind in comparisons:
        y={x['case']:x for x in groups[(s,h,m,p2,v2)]}
        paired=[(a,y[a['case']]) for a in z]
        pairs.append(dict(stratum=s,horizon=h,method=m,policy=p,mode=v,reference_policy=p2,reference_mode=v2,kind=kind,n=len(z),delta_AC1=sum(int(a['top1'])-int(b['top1']) for a,b in paired),delta_MRR=sum(a['mrr']-b['mrr'] for a,b in paired)/len(z),top1_lost=sum(not a['top1'] and b['top1'] for a,b in paired),top1_gained=sum(a['top1'] and not b['top1'] for a,b in paired),root_rank_worse=sum(a['mrr']<b['mrr'] for a,b in paired),root_rank_better=sum(a['mrr']>b['mrr'] for a,b in paired),root_rank_equal=sum(a['mrr']==b['mrr'] for a,b in paired),different_service_rankings=sum(a.get('service_ranks')!=b.get('service_ranks') for a,b in paired)))
dump_csv('paired.csv',pairs)
canonical=[x for x in allr if x['mode']=='canonical']; bad=[x for x in canonical if not x.get('canonical_exact',False)]
audit=dict(cases=len(plan),conditions=len(allr),failed=sum(x['status']!='ok' for x in allr),empty=sum(x.get('empty',False) for x in allr),raw_metric_condition_rows=metricrows,canonical_conditions=len(canonical),canonical_vector_mismatches=len(mismatch),canonical_scalar_mismatches=len(bad),complete_metric_comparisons=sum(x.get('complete_metrics',0) for x in allr if x['mode']!='canonical'),complete_score_or_inclusion_mismatch=sum(x.get('complete_parity_bad',0) for x in allr),canonical_nonexact_case_keys=[{k:x.get(k) for k in ['case','policy','horizon','method','rank','status']} for x in bad])
(R/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps(audit,indent=2))
for x in summ:
    if x['stratum'] in ('all','tt_cpu','tt_delay') and x['policy'] in ('full','rr16','hash16','balanced16','burst16p1','burst16p8') and x['method']=='nsigma':
        print(x['stratum'],x['horizon'],x['policy'],x['mode'],x['AC1'],round(x['MRR'],4),round(x['mean_eligible'],1),x['target_absent'])

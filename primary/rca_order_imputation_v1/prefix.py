import gzip,json,csv,collections
from pathlib import Path
import numpy as np
R=Path(__file__).parent; plan=json.loads((R/'case_plan.json').read_text())
groups=collections.defaultdict(list); rows=[]
for c in plan:
    j=json.loads(gzip.decompress((R/'checkpoints'/f"{c['case']}.json.gz").read_bytes()))
    m=[x for x in j['metrics'] if x['method']=='nsigma' and x['horizon']=='full']
    for canonical in [x for x in m if x['mode']=='canonical']:
        policy=canonical['policy']; carry=next(x for x in m if x['mode']=='carry_nozero' and x['policy']==policy)
        for i,col in enumerate(canonical['cols']):
            root=col.split('_')[0].replace('-db','')==c['root_cause_service']
            observed=canonical['observed_normal'][i]; prefix=canonical['normal_n'][i]-carry['normal_n'][i]
            row=dict(case=c['case'],system=c['system'],fault=c['fault'],policy=policy,key=col,root_metric=root,actual_normal_observations=observed,missing_entire_normal=not observed,missing_prefix_seconds=prefix)
            rows.append(row)
            for stratum in ('all',c['system']+'_'+c['fault']): groups[(stratum,policy,root)].append(row)
def csvwrite(path,rows):
    with (R/path).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
csvwrite('prefix_metric_rows.csv',rows)
summ=[]
for (s,p,root),z in sorted(groups.items()):
    x=[r['missing_prefix_seconds'] for r in z if not r['missing_entire_normal']]
    summ.append(dict(stratum=s,policy=p,root_metric=root,metrics=len(z),missing_entire_normal=len(z)-len(x),nonzero_prefix=sum(v>0 for v in x),prefix_mean=float(np.mean(x)) if x else None,prefix_median=float(np.median(x)) if x else None,prefix_p95=float(np.percentile(x,95)) if x else None,maximum=max(x) if x else None))
csvwrite('prefix_summary.csv',summ)
for x in summ:
    if x['stratum'] in ('all','tt_delay'):print(x)

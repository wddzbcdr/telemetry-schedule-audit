from pathlib import Path
from collections import defaultdict
from statistics import mean
import csv,json
base=Path(__file__).resolve().parent.parent
src=base/'ease_rca_feasibility_v1'
rows=[]
for n,sub in [(12,'results'),(72,'results72')]:
 for p in sorted((src/sub).glob('*.json')):
  for x in json.loads(p.read_text()):
   assert x['status']=='ok' and not x['error'] and not x['warnings'] and not x['fallback_flag']
   assert x['root_cause_service'] in x['ranks']
   assert x['rank']==x['ranks'].index(x['root_cause_service'])+1
   assert x['input_rows_normal']==600
   assert x['input_rows_post']==(600 if x['horizon']=='full600' else 60)
   assert x['actual_retained']<=x['planned_retained']<=x['planned_all']
   rows.append(dict(cohort=n,case=x['case'],horizon=x['horizon'],policy=x['policy'],rank=x['rank'],actual=x['actual_retained'],planned=x['planned_retained']))
assert len(rows)==672
a=defaultdict(dict)
for x in rows:
 k=x['cohort'],x['horizon'],x['policy'];assert x['case'] not in a[k];a[k][x['case']]=x
for n in (12,72):
 for h in ('full600','short60'):
  for p in ('full','rr16','burst16p1','burst16p8'):
   v=a[n,h,p];assert len(v)==n
   print(n,h,p,'AC1',sum(x['rank']==1 for x in v.values()),'MRR',round(mean(1/x['rank'] for x in v.values()),8))
  if h=='full600':
   correct=[{k for k,x in a[n,h,p].items() if x['rank']==1} for p in ('full','rr16','burst16p1','burst16p8')]
   assert all(x==correct[0] for x in correct)
  else:
   v=a[n,h,'full'];u=a[n,h,'rr16']
   retain=sum(v[k]['rank']==1 and u[k]['rank']==1 for k in v);gain=sum(v[k]['rank']!=1 and u[k]['rank']==1 for k in v)
   print('paired RR vs full',n,'retain/gain',retain,gain)
   if n==72:assert (retain,gain)==(10,3)
out=base/'diagnostic_manuscript_v07/supplement/S33_ease_derived_rank_audit.csv'
with out.open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print('PASS: 672 source-derived rank records and known windows; no new ranker execution.')

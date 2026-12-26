import json,gzip
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent
rows=[];differences=[]
for c in json.loads((R/'case_plan.json').read_text()):
 j=json.loads(gzip.decompress((R/'checkpoints'/f"{c['case']}.json.gz").read_bytes()));ds={x['horizon']:x for x in j['detail']}
 for x in j['rows']:
  d=ds[x['horizon']];cols=[d['cols'][i] for i in d['common_indices']]
  a=np.array(x['scores']);b=np.array(x['vector_scores']);bad=np.flatnonzero(~np.isclose(a,b,rtol=1e-10,atol=1e-12))
  order=sorted(range(len(cols)),key=lambda i:b[i],reverse=True)
  sr=list(dict.fromkeys(cols[i].split('_')[0].replace('-db','') for i in order));root=x['root_cause_service'];vr=sr.index(root)+1 if root in sr else None
  assert len(bad)==x['vector_score_mismatch']
  if len(bad) or not x['vector_service_equal']:
   rows.append({k:x[k] for k in ['case','cohort','horizon','policy','mode','rank','vector_service_equal','vector_rank_equal','vector_score_mismatch']}|{'vector_root_rank':vr,'root_rank_diff':vr!=x['rank']})
  for i in bad:
   differences.append({k:x[k] for k in ['case','cohort','horizon','policy','mode']}|{'metric':cols[i],'scalar':float(a[i]),'vector':float(b[i]),'abs_diff':float(abs(a[i]-b[i])),'rel_diff':float(abs(a[i]-b[i])/max(abs(a[i]),1e-300))})
(R/'numerical_audit.json').write_text(json.dumps({'order_or_score_mismatch_conditions':rows,'score_mismatch_details':differences},indent=2)+'\n')
print('service/score audit conditions',len(rows),'root_rank_diff',sum(x['root_rank_diff'] for x in rows),'score mismatch details',len(differences))
for x in differences:print(x)

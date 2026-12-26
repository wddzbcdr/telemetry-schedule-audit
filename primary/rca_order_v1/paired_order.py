import pandas as pd
from pathlib import Path
import json
p=Path(__file__).resolve().parent
d=pd.read_csv(p/'case_results.csv')
rows=[]
for strata in [('all',d)]+[(str(k),g) for k,g in d.groupby(['system','fault'])]:
 name,g=strata
 for (h,m),x in g.groupby(['horizon','method']):
  base=x[x.policy=='rr16'].set_index('case')
  for pol in sorted(x.policy.unique()):
   y=x[x.policy==pol].set_index('case').loc[base.index]
   assert list(y.index)==list(base.index)
   rows.append(dict(stratum=name,horizon=h,method=m,policy=pol,n=len(y),reference_AC1=int(base.top1.sum()),AC1=int(y.top1.sum()),
                delta_AC1=int(y.top1.sum()-base.top1.sum()),lost=int((base.top1&~y.top1).sum()),gained=int((~base.top1&y.top1).sum()),
                delta_MRR=float(y.reciprocal_rank.mean()-base.reciprocal_rank.mean()),
                failures=int((y.status!='ok').sum()),ref_failures=int((base.status!='ok').sum()),
                finite_count_ratio=float(y.sent_count.sum()/base.sent_count.sum()),opportunity_ratio=float(y.opportunities.sum()/base.opportunities.sum()),
                peak_records_s=int(y.peak_records_s.max()),peak_opportunities_s=int(y.peak_opportunities_s.max())))
pd.DataFrame(rows).to_csv(p/'paired_rr16.csv',index=False)
print(pd.DataFrame(rows).query("stratum=='all'").to_string(index=False))

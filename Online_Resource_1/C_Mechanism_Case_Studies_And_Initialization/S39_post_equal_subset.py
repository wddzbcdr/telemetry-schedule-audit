"""Posthoc explanatory subset: only same post reconstructions under both states and policies."""
import csv
cov={(r['case'],r['policy'],r['horizon']):r for r in csv.DictReader(open('coverage.csv'))}
rows=list(csv.DictReader(open('paired_policy.csv')));out=[]
for cohort,a,b in [('disk_socket','rr16','burst16p1'),('cpu_delay','rr16','burst16p1'),('cpu_delay','balanced16','rr16')]:
 for h in ('full','short60'):
  for mode in ('canonical','carry_nozero'):
   for state in ('cold','warm'):
    v=[r for r in rows if r['cohort']==cohort and r['a_policy']==a and r['b_policy']==b and r['state']==state and r['mode']==mode and r['horizon']==h and r['eligibility']=='all_common_']
    field='different_post_zero_filled_cells' if mode=='canonical' else 'different_post_cells'
    same=[r for r in v if all(int(cov[(r['case'],p,h)][field])==0 for p in (a,b))]
    out.append(dict(cohort=cohort,a_policy=a,b_policy=b,horizon=h,mode=mode,state=state,n=len(same),n_original=len(v),a_AC1=sum(r['a_top1']=='True' for r in same),b_AC1=sum(r['b_top1']=='True' for r in same),excluded=';'.join(r['case'] for r in v if r not in same)))
with open('post_equal_subset.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)

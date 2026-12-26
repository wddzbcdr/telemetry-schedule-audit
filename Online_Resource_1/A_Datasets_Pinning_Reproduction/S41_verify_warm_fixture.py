import sys,pathlib,csv
from audit_pairs import read_rows,compare
r=read_rows(sys.argv[1]);ref=list(csv.DictReader(open(sys.argv[2])));count=0
for a,b,c in [('rr16','burst16p1','disk_socket'),('rr16','burst16p1','cpu_delay'),('balanced16','rr16','cpu_delay')]:
 for h in ['full','short60']:
  z=compare(r,a,b,['cold','warm'],c+'_'+h)
  for v in z['variants']:
   q=next(x for x in ref if (x['scope'],x['a_policy'],x['b_policy'],x['horizon'],x['state'],x['mode'],x['eligibility'])==(c,a,b,h,v['variant'],'canonical','all_common_'))
   for k,j in [('n','n'),('A_correct','a_AC1'),('B_correct','b_AC1'),('A_minus_B_correct','delta_AC1'),('A_only_correct','gained'),('B_only_correct','lost'),('both_correct','joint_correct'),('same_exact_rank','same_rank'),('A_absent','a_root_absent'),('B_absent','b_root_absent')]:assert v[k]==int(q[j]);count+=1
   assert abs(v['A_minus_B_MRR']-float(q['mean_MRR_delta']))<1e-14;count+=1
print('Direct audit fixture: 6 pair/horizon comparisons, 12 variant summaries,',count,'scalar fields exact against existing warm-state summary.')

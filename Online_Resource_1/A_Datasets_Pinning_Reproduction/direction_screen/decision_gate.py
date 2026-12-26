"""Candidate evaluation rule using existing validated paired aggregate results.
Not a new scorer, inferential confidence interval, or recommendation of acquisition order.
"""
import csv,json
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent.parent
def rows(p):return list(csv.DictReader(open(p)))
def decide(ds):
    lo,hi=min(ds),max(ds)
    if lo>0:return 'A consistently ahead within tested arms'
    if hi<0:return 'B consistently ahead within tested arms'
    if lo==hi==0:return 'equal aggregate counts (not equivalence)'
    if lo<0<hi:return 'sign reversal: no unconditioned preference'
    return 'tie in at least one arm: no unconditioned strict preference'
def result(label,n,arms):
    diffs={k:int(a)-int(b) for k,(a,b) in arms.items()}
    return dict(label=label,n=n,paired_counts=arms,delta_counts=diffs,delta_percentage_point_range=[100*min(diffs.values())/n,100*max(diffs.values())/n],decision=decide(list(diffs.values())))
warm=rows(R/'data/paired_policy_summary.csv')
output=[]
for scope,A,B in [('disk_socket','rr16','burst16p1'),('cpu_delay','rr16','burst16p1'),('all','balanced16','rr16')]:
    for h in ['full','short60']:
        f=[x for x in warm if x['scope']==scope and x['a_policy']==A and x['b_policy']==B and x['horizon']==h and x['eligibility']=='all_common_']
        if not f: continue
        assert len(f)==4 and len({x['n'] for x in f})==1 and all(int(x['a_root_absent'])==int(x['b_root_absent'])==0 for x in f)
        output.append(result(f'RE2 {scope}: {A} versus {B} {h}',int(f[0]['n']),{x['state']+'/'+x['mode']:(int(x['a_AC1']),int(x['b_AC1'])) for x in f}))
grand=rows(R/'data/S44_grand_paired_summary.csv')
for m in ['nsigma','baro']:
    for h in ['full','short60']:
        for pair in ['rr16__burst16p1','rr16__burst16p8']:
            f=[x for x in grand if x['method']==m and x['horizon']==h and x['pair']==pair]
            if not f: continue
            # Keep fixed-actual branch separate from carried representation; scopes differ.
            for branch,modes in [('carry',['canonical','nozero']),('fixed actual',['fixed_actual_canonical','fixed_actual_nozero'])]:
                g=[x for x in f if x['mode'] in modes];assert len(g)==2 and len({x['N'] for x in g})==1
                output.append(result(f'RE1 {m} {h} {pair} ({branch})',int(g[0]['N']),{x['mode']:(int(x['rr_correct']),int(x['burst_correct'])) for x in g}))
(R/'decision_gate_results.json').write_text(json.dumps(output,indent=2)+'\n')
for x in output:print(x['label'],x['delta_counts'],x['decision'])
assert decide([1,2])=='A consistently ahead within tested arms'
assert decide([-1,-2])=='B consistently ahead within tested arms'
assert decide([-1,1]).startswith('sign reversal')
assert decide([0,0]).startswith('equal aggregate')
assert decide([0,2]).startswith('tie')

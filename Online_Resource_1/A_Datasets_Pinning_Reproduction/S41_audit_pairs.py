"""Paired comparison audit of already-computed case-level ranks. Not a fault localizer."""
import argparse,csv,json,math,collections,pathlib
if not __debug__:raise RuntimeError("Run without -O; input-integrity assertions must remain enabled")

def rank(s):
 if s is None or str(s).strip()=='':return None
 v=int(s)
 if v<1:raise ValueError('root_rank must be positive or empty')
 return v

def read_rows(path):
 req={'case','root','policy','variant','window','status','rank','eligible','planned','actual'}
 with open(path,newline='') as f:
  r=csv.DictReader(f);assert req.issubset(r.fieldnames),f'missing fields {req-set(r.fieldnames)}';rows=[];seen=set()
  for x in r:
   key=tuple(x[k] for k in ('case','policy','variant','window'));assert key not in seen,('duplicate condition',key);seen.add(key)
   for k in ('case','root','policy','variant','window','status'):assert x[k].strip(),('empty identifier',k)
   x['rank']=rank(x['rank']);x['eligible']=int(x['eligible']);x['planned']=int(x['planned']);x['actual']=int(x['actual']);assert 0<=x['actual']<=x['planned'] and x['eligible']>=0
   assert x['status'] in ('ok','empty','failed')
   if x['status']!='ok':assert x['rank'] is None
   if x['rank'] is not None:assert x['rank']<=x['eligible']
   rows.append(x)
 return rows

def compare(rows,pa,pb,variants,window):
 assert pa!=pb and len(variants)>=2 and len(set(variants))==len(variants)
 d={(x['policy'],x['variant'],x['case']):x for x in rows if x['window']==window and x['policy'] in (pa,pb) and x['variant'] in variants}
 sets=[{c for p,v,c in d if p==po and v==ve} for po in (pa,pb) for ve in variants];base=sets[0];assert base and all(z==base for z in sets),'mismatched case sets; cannot silently drop cases'
 cs=sorted(base);all_labels=collections.defaultdict(set)
 for c in cs:
  for p in (pa,pb):
   xs=[d[p,v,c] for v in variants]
   assert len({(x['planned'],x['actual']) for x in xs})==1,('actual/planned acquisition changed within policy across variants',p,c)
   for x in xs:all_labels[c].add(x['root'])
  assert len(all_labels[c])==1,('label mismatch',c)
 summaries=[];per={}
 for v in variants:
  a=[d[pa,v,c] for c in cs];b=[d[pb,v,c] for c in cs]
  aa=[x['rank']==1 for x in a];bb=[x['rank']==1 for x in b];rra=[x['rank'] for x in a];rrb=[x['rank'] for x in b]
  n=len(cs);sa=sum(aa);sb=sum(bb);g=sum(x and not y for x,y in zip(aa,bb));l=sum(y and not x for x,y in zip(aa,bb));assert sa-sb==g-l
  per[v]=list(zip(aa,bb,rra,rrb));delta=sum((1/x if x else 0)-(1/y if y else 0) for x,y in zip(rra,rrb))/n
  summaries.append({'variant':v,'n':n,'A_correct':sa,'B_correct':sb,'A_minus_B_correct':sa-sb,'A_minus_B_MRR':delta,'A_only_correct':g,'B_only_correct':l,'both_correct':sum(x and y for x,y in zip(aa,bb)),'neither_correct':sum(not x and not y for x,y in zip(aa,bb)),'same_exact_rank':sum(x==y for x,y in zip(rra,rrb)),'A_absent':sum(x is None for x in rra),'B_absent':sum(x is None for x in rrb),'A_failed':sum(x['status']=='failed' for x in a),'B_failed':sum(x['status']=='failed' for x in b),'mean_eligible_A':sum(x['eligible'] for x in a)/n,'mean_eligible_B':sum(x['eligible'] for x in b)/n,'plan_A':sum(x['planned'] for x in a),'plan_B':sum(x['planned'] for x in b),'actual_A':sum(x['actual'] for x in a),'actual_B':sum(x['actual'] for x in b)})
 first=summaries[0];pref=lambda i:(i>0)-(i<0);s0=pref(first['A_minus_B_correct']);contrasts=[]
 for z in summaries[1:]:
  v=z['variant'];old=per[first['variant']];new=per[v];changed=sum(a!=b for a,b in zip(old,new))
  c={'reference':first['variant'],'variant':v,'reference_delta':first['A_minus_B_correct'],'delta':z['A_minus_B_correct'],'direction_changes':s0!=pref(z['A_minus_B_correct']),'absolute_gap_attenuates':abs(z['A_minus_B_correct'])<abs(first['A_minus_B_correct']),'paired_case_outcomes_or_ranks_changed':changed};contrasts.append(c)
 differs=any(z['direction_changes'] or z['reference_delta']!=z['delta'] or z['paired_case_outcomes_or_ranks_changed'] for z in contrasts)
 return {'window':window,'policy_A':pa,'policy_B':pb,'case_count':len(cs),'variants':summaries,'contrast_vs_reference':contrasts,'declared_decision':'representation_sensitive' if differs else 'no_change_observed_in_tested_variants','scope_note':'Equal acquisition counts within each policy across variants verified. Equal opportunity COUNT is not equal key multiset or cost; caller must verify source/mask identity using acquisition evidence separately. Sensitivity is descriptive, no p-value or preferred deployable policy. Absent/failed/empty ranks contribute zero reciprocal rank. The audit rejects missing cases, duplicate/label mismatches and changed actual counts within a policy. No causal inference. No equivalence if input scope is different.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--policy-a',required=True);p.add_argument('--policy-b',required=True);p.add_argument('--variants',nargs='+',required=True);p.add_argument('--window',required=True);p.add_argument('--out');a=p.parse_args();r=compare(read_rows(a.input),a.policy_a,a.policy_b,a.variants,a.window);s=json.dumps(r,indent=2,allow_nan=False)+'\n'
 if a.out:pathlib.Path(a.out).write_text(s)
 else:print(s,end='')
if __name__=='__main__':main()

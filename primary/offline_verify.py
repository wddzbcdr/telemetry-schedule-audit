"""Independent stdlib-only reaggregation of bundled Nsigma compact tables."""
import csv,json,math
from pathlib import Path
from collections import defaultdict
R=Path(__file__).resolve().parent/'offline'
checks=defaultdict(int)
def read(stage,name):return list(csv.DictReader((R/stage/name).open()))
def b(v):return str(v).lower() in ('true','1','1.0')
def f(v):return float(v) if v not in ('',None) else None
def i(v):return int(float(v))
def eq(a,z,tag):
 if not math.isclose(float(a),float(z),rel_tol=1e-12,abs_tol=1e-12):raise AssertionError((tag,a,z))
 checks[tag.split(':')[0]]+=1
def metrics(g,metric='mrr',rank='root_rank'):
 return len(g),sum(b(x['top1']) for x in g),sum(float(x[metric]) for x in g)/len(g),sum(x[rank]!='' for x in g),sum(x['status']!='ok' for x in g)
def stratum(x,s):return s=='all' or x['system']+'_'+x['fault']==s
def scope(x,s):return s=='all' or x['cohort']==s or x['cohort']+'_'+x['system']+'_'+x['fault']==s
def pair(a,z,metric='mrr'):
 aa={x['case']:x for x in a};zz={x['case']:x for x in z};assert aa.keys()==zz.keys()
 return dict(n=len(aa),delta_AC1=sum(b(aa[c]['top1'])-b(zz[c]['top1']) for c in aa),delta_MRR=sum(float(aa[c][metric])-float(zz[c][metric]) for c in aa)/len(aa),lost=sum(not b(aa[c]['top1']) and b(zz[c]['top1']) for c in aa),gained=sum(b(aa[c]['top1']) and not b(zz[c]['top1']) for c in aa))
def index_stratum(d):
 out=defaultdict(list)
 for x in d:
  for s in ('all',x['system']+'_'+x['fault']):out[(s,x['horizon'],x.get('mode',''),x['policy'])].append(x)
 return out
def index_scope(d):
 out=defaultdict(list)
 for x in d:
  for s in ('all',x['cohort'],x['cohort']+'_'+x['system']+'_'+x['fault']):out[(s,x['horizon'],x['mode'],x['policy'])].append(x)
 return out
def baseline(stage):
 d=read(stage,'case_results.csv');s=json.loads((R/stage/'summary.json').read_text())
 for typ in ['groups','system_fault_groups']:
  for key,v in s[typ].items():
   parts=key.split('|');h,m,p=parts[-3:]
   if m!='nsigma':continue
   g=[x for x in d if x['horizon']==h and x['policy']==p and (typ=='groups' or [x['system'],x['fault']]==parts[:2])]
   n,ac,mrr,rankable,fail=metrics(g,'reciprocal_rank')
   for a,z in [(n,v['cases']),(ac,v['AC1']),(mrr,v['MRR']),(fail,v['failed'])]:eq(a,z,stage+':'+key)
 return len(d)
def imputation(stage):
 d=read(stage,'case_results.csv');idx=index_stratum(d)
 for v in read(stage,'summary.csv'):
  g=idx[(v['stratum'],v['horizon'],v['mode'],v['policy'])]
  n,ac,mrr,rankable,fail=metrics(g,rank='rank')
  for a,z in [(n,v['n']),(ac,v['AC1']),(mrr,v['MRR']),(fail,v['failed']),(n-rankable,v['target_absent'])]:eq(a,z,stage+':summary')
 for v in read(stage,'paired.csv'):
  a=idx[(v['stratum'],v['horizon'],v['mode'],v['policy'])]
  z=idx[(v['stratum'],v['horizon'],v['reference_mode'],v['reference_policy'])]
  q=pair(a,z)
  for k,l in [('n','n'),('delta_AC1','delta_AC1'),('delta_MRR','delta_MRR'),('lost','top1_lost'),('gained','top1_gained')]:eq(q[k],v[l],stage+':paired')
 return len(d)
def sweep(stage):
 d=read(stage,'case_results.csv');idx=index_stratum(d)
 for v in read(stage,'phase_summary.csv'):
  g=idx[(v['stratum'],v['horizon'],v['mode'],v['policy'])]
  n,ac,mrr,rankable,fail=metrics(g)
  for a,z in [(n,v['n']),(ac,v['AC1']),(mrr,v['MRR']),(rankable,v['rankable']),(fail,v['failed']),(sum(i(x['observed']) for x in g),v['observed']),(sum(i(x['opportunities']) for x in g),v['opportunities']),(max(i(x['peak_observed']) for x in g),v['peak_observed'])]:eq(a,z,stage+':summary')
 for v in read(stage,'paired_phases.csv'):
  r=i(v['phase']);q=r if v['kind']=='same_rotation' else 0
  a=idx[(v['stratum'],v['horizon'],v['mode'],f'rr16r{q}')];z=idx[(v['stratum'],v['horizon'],v['mode'],f'burst16p{r}')];p=pair(a,z)
  for k,l in [('n','n'),('delta_AC1','delta_AC1'),('delta_MRR','delta_MRR'),('lost','rr_lost'),('gained','rr_gained')]:eq(p[k],v[l],stage+':paired_phases')
 # phase ranges independently summarized from already checked per-phase comparisons
 pr=read(stage,'paired_phases.csv')
 for v in read(stage,'paired_phase_ranges.csv'):
  g=[x for x in pr if all(x[k]==v[k] for k in ['stratum','horizon','mode','kind'])]
  assert len(g)==16
  for k in ['delta_AC1','delta_MRR']:
   a=[float(x[k]) for x in g]
   for suffix,val in [('min',min(a)),('max',max(a)),('mean',sum(a)/len(a)),('range',max(a)-min(a))]:eq(val,v[k+'_'+suffix],stage+':paired_phase_ranges')
 if stage=='rca_phase_complete90_v1':
  groups=defaultdict(set)
  for x in d:
   if x['family']!='full':groups[(x['case'],x['horizon'])].add(i(x['opportunities']))
  assert len(groups)==180 and all(len(s)==1 for s in groups.values())
  checks[stage]+=len(groups)
  for v in read(stage,'endpoint_summary.csv'):
   g=idx[(v['stratum'],v['horizon'],v['mode'],v['policy'])]
   delta=sum(b(x['top1'])-b(x['original_top1']) for x in g);dm=sum(float(x['mrr'])-float(x['original_mrr']) for x in g)/len(g)
   for a,z in [(len(g),v['n']),(delta,v['delta_AC1']),(dm,v['delta_MRR']),(sum(i(x['observed'])-i(x['original_observed']) for x in g),v['delta_observed']),(sum(i(x['opportunities'])-i(x['original_opportunities']) for x in g),v['delta_opportunities'])]:eq(a,z,stage+':endpoint')
 return len(d)
def calibration(stage):
 d=read(stage,'case_results.csv');idx=index_scope(d)
 for v in read(stage,'summary.csv'):
  g=idx[(v['scope'],v['horizon'],v['mode'],v['policy'])]
  n,ac,mrr,rankable,fail=metrics(g,rank='rank')
  for a,z in [(n,v['n']),(ac,v['AC1']),(mrr,v['MRR']),(rankable,v['root_rankable']),(fail,v['failed']),(sum(b(x['root_common']) for x in g),v['root_common']),(sum(i(x['post_max_equal_full']) for x in g)/sum(i(x['common_keys']) for x in g),v['post_max_equal_full_fraction']),(sum(i(x['target_post_max_equal_full']) for x in g)/sum(i(x['common_target_keys']) for x in g),v['target_post_max_equal_full_fraction'])]:eq(a,z,stage+':summary')
 for v in read(stage,'between_masks.csv'):
  a=idx[(v['scope'],v['horizon'],v['mode'],'rr16')];z=idx[(v['scope'],v['horizon'],v['mode'],v['comparison'].split('_vs_')[1])];p=pair(a,z)
  for k,l in [('n','n'),('delta_AC1','delta_AC1'),('delta_MRR','delta_MRR'),('lost','rr_lost'),('gained','rr_gained')]:eq(p[k],v[l],stage+':between')
 for v in read(stage,'within_mask_calibration.csv'):
  a=idx[(v['scope'],v['horizon'],v['mode'],v['policy'])];z=idx[(v['scope'],v['horizon'],'oracle_full_pre',v['policy'])];p=pair(a,z)
  for k,l in [('n','n'),('delta_AC1','delta_AC1'),('delta_MRR','delta_MRR'),('lost','calibration_lost'),('gained','calibration_gained')]:eq(p[k],v[l],stage+':within')
 a=read(stage,'catalog_attrition.csv')
 for v in read(stage,'catalog_summary.csv'):
  g=[x for x in a if x['cohort']==v['cohort'] and x['horizon']==v['horizon']]
  for x,y in [(len(g),v['cases']),(sum(b(x['root_common']) for x in g),v['root_common']),(sum(i(x['common_keys']) for x in g)/sum(i(x['source_keys']) for x in g),v['global_retained_fraction']),(sum(i(x['common_target_keys']) for x in g),v['included_target_keys'])]:eq(x,y,stage+':catalog')
 return len(d)
if __name__=='__main__':
 out={}
 for s in ['rca_rank_heldout90_v1','rca_order_v1']:out[s]=baseline(s)
 for s in ['rca_imputation_v1','rca_order_imputation_v1']:out[s]=imputation(s)
 for s in ['rca_phase_sweep90_v1','rca_phase_complete90_v1']:out[s]=sweep(s)
 out['rca_calibration_oracle162_v1']=calibration('rca_calibration_oracle162_v1')
 print(json.dumps({'compact_case_rows':out,'independent_checks':dict(checks),'total_checks':sum(checks.values()),'status':'PASS'},indent=2))

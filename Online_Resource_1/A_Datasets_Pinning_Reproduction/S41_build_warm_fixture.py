import csv,argparse,pathlib
p=argparse.ArgumentParser();p.add_argument('warm_case_csv');p.add_argument('out');a=p.parse_args();out=[]
for r in csv.DictReader(open(a.warm_case_csv)):
 if r['mode']!='canonical':continue
 out.append({'case':r['case'],'root':r['root_cause_service'],'policy':r['policy'],'variant':r['state'],'window':r['cohort']+'_'+r['horizon'],'status':r['status'],'rank':r['all_common_root_rank'],'eligible':r['all_common_eligible'],'planned':r['scored_opportunities'],'actual':r['scored_actual']})
assert len(out)==2880
with open(a.out,'w',newline='') as f:w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)

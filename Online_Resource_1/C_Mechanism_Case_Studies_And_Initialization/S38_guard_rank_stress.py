import gzip,json,csv,pathlib,collections,sys
D=pathlib.Path(sys.argv[1]);E=pathlib.Path(sys.argv[2]);O=pathlib.Path(sys.argv[3]);O.mkdir(exist_ok=True)
exc=list(csv.DictReader(open(E))); affected=collections.defaultdict(set)
for r in exc:affected[r['case']].add(r['metric'])
assert len(exc)==27 and len(affected)==14 and set.union(*affected.values())=={'ts-admin-travel-service_latency-90'}
def service(m):return m.split('_')[0].replace('-db','')
def sr(r):return list(dict.fromkeys(map(service,r)))
def rank(root,sl):return sl.index(root)+1 if root in sl else None
rows=[];case_set=set()
for f in sorted(D.glob('*.json.gz')):
 d=json.load(gzip.open(f,'rt'));assert len(d['rows'])==24
 for r in d['rows']:
  c=r['case'];case_set.add(c);root=r['root_cause_service'];old=r['metric_ranks'];sl=sr(old);assert sl==r['service_ranks'];orig=rank(root,sl);assert orig==r['rank'];assert (orig==1)==r['top1'];assert (1/orig if orig else 0)==r['mrr'];
  blocked=affected.get(c,set());filtered=[m for m in old if m not in blocked];news=sr(filtered);new=rank(root,news);nremoved=len(old)-len(filtered);assert nremoved<=len(blocked);assert not nremoved or c in affected
  rows.append(dict(case=c,cohort=r['cohort'],horizon=r['horizon'],policy=r['policy'],mode=r['mode'],affected=c in affected,removed=nremoved,root=root,rank_before=orig,rank_after=new,mrr_before=1/orig if orig else 0,mrr_after=1/new if new else 0,top1_before=orig==1,top1_after=new==1,changed_rank=orig!=new,service_order_changed=sl!=news,removed_metric=';'.join(sorted(blocked.intersection(old))),root_present_after=new is not None))
assert len(case_set)==162 and len(rows)==3888
G=collections.defaultdict(list)
for r in rows:
 for k in ['all',r['cohort']]:G[k,r['horizon'],r['policy'],r['mode']].append(r)
summary=[]
for (scope,h,p,m),rr in sorted(G.items()):summary.append(dict(scope=scope,horizon=h,policy=p,mode=m,n=len(rr),top1_before=sum(r['top1_before'] for r in rr),top1_after=sum(r['top1_after'] for r in rr),mrr_before=sum(r['mrr_before'] for r in rr)/len(rr),mrr_after=sum(r['mrr_after'] for r in rr)/len(rr),removed=sum(r['removed'] for r in rr),changed_rank=sum(r['changed_rank'] for r in rr),changed_service_order=sum(r['service_order_changed'] for r in rr),absent_root_after=sum(not r['root_present_after'] for r in rr)))
for n,rr in [('all_conditions.csv',rows),('summary.csv',summary),('changed_root_ranks.csv',[r for r in rows if r['changed_rank']])]:
 with open(O/n,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=(rows[0].keys() if n=='changed_root_ranks.csv' else rr[0].keys()));w.writeheader();w.writerows(rr)
print('All 3888 original scalar service ranks, top1 and MRR reproduced from metric ordering. Removed',sum(r['removed'] for r in rows),'metric rows in',len({r['case'] for r in rows if r['removed']}),'cases. Changed service order',sum(r['service_order_changed'] for r in rows),'root rank changes',sum(r['changed_rank'] for r in rows),'top1 changes',sum(r['top1_before']!=r['top1_after'] for r in rows),'root absent after',sum(not r['root_present_after'] for r in rows));
for r in rows:
 if r['changed_rank']:print(r)
print('Primary case-count contrasts:')
for r in summary:
 if r['scope']=='all' and r['horizon']=='full' and r['policy'] in ('rr16','burst16p1'):print(r)

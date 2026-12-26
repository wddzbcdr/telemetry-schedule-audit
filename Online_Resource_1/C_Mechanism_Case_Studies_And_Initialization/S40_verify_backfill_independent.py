import pathlib,gzip,csv,json,collections,sys
root=pathlib.Path(sys.argv[1]);files=sorted(root.glob('checkpoints/*.json.gz'));assert len(files)==162
checks=collections.Counter();cov=[];allrows=[]
def integer(x):return None if x is None or x=='' else int(x)
def sr(v):return list(dict.fromkeys(x.split('_')[0].replace('-db','') for x in v))
for p in files:
 d=json.load(gzip.open(p,'rt'));rr=d['rows'];metrics=d['ranks'];fa=collections.defaultdict(list)
 for x in d['first_acquisitions']:
  fa[x['policy']].append(x);checks['first_records']+=1
  t=integer(x['first_acq_index']);u=integer(x['first_source_index']);at=integer(x['first_acq_timestamp']);st=integer(x['first_source_timestamp'])
  if t is not None:assert u is not None and t>=u and at>=st and at-t==st-u;checks['source_index_timestamp']+=1
  else:assert at is None
 for x in d['coverage']:
  G=fa[x['policy']];n=x['normal_rows'];post=x['post_rows'];H=n+post;A=[integer(v['first_acq_index']) for v in G];T=[a for a in A if a is not None];W=[a for a in T if a<H];X=[a for a in T if a>=H]
  expected={
    'source_keys':len(A),'source_keys_ever_observed':sum(integer(v['first_source_index']) is not None for v in G),'retained_ever_observed_full':len(T),'retained_ever_observed_horizon':len(W),'keys_never_acquired_full':len(A)-len(T),'keys_never_acquired_horizon':len(A)-len(W),
    'keys_first_at_or_after_marker_full':sum(a>=n for a in T),'keys_first_at_or_after_marker_within_horizon':sum(a>=n for a in W),'keys_first_at_or_beyond_horizon':len(X),
    'card_full_backfilled_prefix_cells':sum(min(a,H) for a in T),'card_full_backfilled_normal_cells':sum(min(a,n) for a in T),'card_full_backfilled_post_cells':sum(max(0,min(a,H)-n) for a in T),'card_full_normal_from_post_marker_cells':sum(n for a in T if a>=n),'card_full_backfilled_from_beyond_horizon_cells':len(X)*H,'card_full_normal_from_beyond_horizon_cells':len(X)*n,'card_full_post_from_beyond_horizon_cells':len(X)*post,
    'card_crop_backfilled_prefix_cells':sum(W),'card_crop_backfilled_normal_cells':sum(min(a,n) for a in W),'card_crop_backfilled_post_cells':sum(max(0,a-n) for a in W),'card_crop_normal_from_post_marker_cells':sum(n for a in W if a>=n),'card_full_residual_zero_cells':(len(A)-len(T))*H,'card_crop_residual_zero_cells':(len(A)-len(W))*H}
  for k,v in expected.items():assert x[k]==v,(x['case'],x['policy'],x['horizon'],k,x[k],v)
  checks['provenance_identities']+=len(expected);cov.append(x)
 for r in rr:
  pol,h,mode=[r[k] for k in ('policy','horizon','mode')];order=metrics['|'.join([pol,h,mode])];assert len(order)==len(set(order));within=set.intersection(*(set(v) for k,v in metrics.items() if k.split('|')[:2]==[pol,h]));across=set.intersection(*(set(v) for k,v in metrics.items() if k.split('|')[1]==h))
  for pr,vals in [('',order),('within_common_',[x for x in order if x in within]),('all_common_',[x for x in order if x in across])]:
   ss=sr(vals);target=r['root_cause_service'];rank=ss.index(target)+1 if target in ss else None;assert rank==r[pr+'root_rank'] and len(vals)==r[pr+'eligible'] and len(ss)==r[pr+'ranked_services'] and (rank==1)==r[pr+'top1'] and (1/rank if rank else 0)==r[pr+'mrr'];checks['rank_support_identities']+=5
  if mode=='canonical':assert r['canonical_prior_parity'];checks['canonical_parity_flags']+=1
  allrows.append(r)
assert len(allrows)==3600 and len(cov)==1440 and checks['first_records']==122827
for scope,N in [('disk_socket',90),('cpu_delay',72)]:
 subset=[x for x in cov if x['cohort']==scope and x['policy']=='rr16' and x['horizon']=='short60'];assert len(subset)==N
 print(scope, 'RR16 prefix full card: total backfill',sum(x['card_full_backfilled_prefix_cells'] for x in subset),'normal from post',sum(x['card_full_normal_from_post_marker_cells'] for x in subset),'beyond prefix',sum(x['card_full_backfilled_from_beyond_horizon_cells'] for x in subset),'crop first normal-from-post',sum(x['card_crop_normal_from_post_marker_cells'] for x in subset))
print('Independent direct checkpoint verification:',dict(checks),'all identities passed.')

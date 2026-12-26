import json,gzip,pathlib,collections,sys
root=pathlib.Path(sys.argv[1]);C=collections.Counter()
for p in root.glob('checkpoints/*.gz'):
 d=json.load(gzip.open(p,'rt'));first=collections.defaultdict(list)
 for x in d['first_acquisitions']:first[x['policy']].append(x)
 for x in d['coverage']:
  if x['horizon']!='short60':continue
  C['short_policy_case']+=1;C['full_card_prefix_cells']+=x['card_full_backfilled_prefix_cells'];C['normal_from_post_marker']+=x['card_full_normal_from_post_marker_cells'];C['beyond_horizon_cells']+=x['card_full_backfilled_from_beyond_horizon_cells'];C['keys_beyond_horizon']+=x['keys_first_at_or_beyond_horizon'];C['rows_with_beyond']+=x['keys_first_at_or_beyond_horizon']>0;C['crop_normal_from_post_marker']+=x['card_crop_normal_from_post_marker_cells'];C['rows_with_crop_cross_marker']+=x['card_crop_normal_from_post_marker_cells']>0
  pol=x['policy'];assert d['ranks'][pol+'|short60|card_full_trace']==d['ranks'][pol+'|short60|card_horizon_cropped'];C['identical_short_ranks']+=1;assert x['card_crop_changed_vs_full_cells']==0;C['identical_short_mats']+=1
  bad={a['key'] for a in first[pol] if a['first_acq_index'] is not None and int(a['first_acq_index'])>=x['normal_rows']};C['cross_marker_keys']+=len(bad);C['rows_cross_marker']+=bool(bad)
  for kk,ranks in d['ranks'].items():
   if kk.split('|')[0]==pol and kk.split('|')[2]!='prior_carry_nozero':
    C['membership_checks']+=len(bad);assert not bad.intersection(ranks)
assert C['identical_short_ranks']==C['identical_short_mats']==720 and C['keys_beyond_horizon']==132 and C['membership_checks']==845
print('Independent origin/score support audit',dict(C),'all verified.')

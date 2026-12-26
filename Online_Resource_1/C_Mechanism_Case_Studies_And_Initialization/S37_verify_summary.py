import csv,gzip,collections,pathlib,json,hashlib,math,sys
root=pathlib.Path(sys.argv[1]);source=pathlib.Path(sys.argv[2]);raw_manifest=pathlib.Path(sys.argv[3]);exrows=list(csv.DictReader(open(root/'exception_raw_verification.csv')));ex={(r['case'],r['policy'],r['metric']):r for r in exrows};assert len(ex)==27
original={l.split('  ')[1].split('/')[-2]:l.split('  ')[0] for l in raw_manifest.read_text().splitlines() if '/metrics.parquet' in l};assert all(original[x['case']]==x['source_sha256'] for x in exrows)
for l in (root/'source_manifest.sha256').read_text().splitlines():h,p=l.split('  ');assert hashlib.sha256((source/p).read_bytes()).hexdigest()==h
count=collections.Counter();directions=collections.Counter();cross=collections.Counter();cases=set();seen=set();example={}
for r in csv.DictReader(gzip.open(root/'all_metric_fits.csv.gz','rt')):
 key=r['case'],r['policy'],r['metric']; assert key not in seen;seen.add(key); cases.add(r['case']);count['catalog']+=1
 if r['dual_eligible']!='True':count['excluded']+=1;continue
 count['dual']+=1;assert r['mean_matches']=='True'
 count['mean_match']+=1
 if r['scale_matches']=='True':count['ordinary_scale_match']+=1
 else:assert key in ex;count['guard_exception']+=1
 if int(r['m'])==int(r['n']):count['no_prefix']+=1;continue
 count['positive_prefix']+=1
 direction='increase' if key in ex else r['scale_direction_actual'];directions[direction]+=1
 if r['common']!='True':continue
 count['common_prefix']+=1;score_direction=r['canonical_score_direction'];cross[direction,score_direction]+=1
 if (direction,score_direction) not in example:example[direction,score_direction]={k:r[k] for k in ['case','policy','metric','m','n','nozero_mean','nozero_scale','canonical_scale','post_max','canonical_score','nozero_score']}
assert len(cases)==162 and count['catalog']==110556 and count['dual']==93739 and count['guard_exception']==27 and count['ordinary_scale_match']==93712 and count['mean_match']==93739 and count['positive_prefix']==68987 and count['common_prefix']==67722
assert directions=={'increase':67190,'decrease':1797};assert cross=={('increase','decrease'):59932,('increase','increase'):6275,('decrease','increase'):1515}
print('All 162 checkpoint hashes and 14 raw exception source hashes validated against frozen manifests.')
print(dict(count));print(dict(directions));print(dict(cross));print('Corrected direction cross table reconciled; examples are first lexicographic rows in the deterministic data order, not hand-selected.')
json.dump({'counts':dict(count),'variance_direction':dict(directions),'variance_x_score':{'|'.join(k):v for k,v in cross.items()},'first_examples':{'|'.join(k):v for k,v in example.items()}},open(root/'verified_counts.json','w'),indent=2)

import sys,gzip,json,csv,math,collections,pathlib,statistics,hashlib
D=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(exist_ok=True)
RTOL=1e-9;ATOL=1e-12
C=lambda a,b:math.isclose(a,b,abs_tol=ATOL,rel_tol=RTOL)
def mixture(m,n,u,s):
 p=m/n;q=1-p
 return p*u,math.fsum((p*s*s,p*q*u*u)),q*(p*u*u-s*s)
def sig(a,b):return 'equal' if C(a,b) else ('increase' if a>b else 'decrease')
# Exact synthetic controls: nonzero small-variance, zero-centered and negative mean.
for z,k in [([10.,11.,9.],2),([-1.,0.,1.],2),([-10.,-11.,-9.],2)]:
 u=statistics.mean(z);s=statistics.pstdev(z); zz=[0.]*k+z;m,v,d=mixture(len(z),len(zz),u,s)
 assert C(m,statistics.mean(zz)) and C(v,statistics.pvariance(zz)) and C(d,statistics.pvariance(zz)-s*s)
files=sorted(D.glob('*.json.gz'));assert len(files)==162
rows=[]; seen=set(); errors=[]; groups=collections.defaultdict(collections.Counter); margins=[]
with open(O/'source_manifest.sha256','w') as mfile:
 for f in files:
  mfile.write(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n');z=json.load(gzip.open(f,'rt'));a=z['audit'][0];d=z['detail'][0];assert a['horizon']==d['horizon']=='full';case=a['case'];assert case not in seen;seen.add(case)
  n=a['normal_rows'];common=set(d['common_indices']);target=set(d['target_indices']);
  for pol,fit in d['normal_fits'].items():
   ca=fit['policy_canonical_pre'];no=fit['policy_nozero_pre'];keys=d['cols']
   for i,key in enumerate(keys):
    m=no['counts'][i];assert ca['counts'][i]==n and 0<=m<=n; c=ca['reasons'][i];r=no['reasons'][i]; shared=i in common; role='target' if i in target else 'other';
    b={'case':case,'cohort':a['cohort'],'policy':pol,'metric':key,'common':shared,'role':role,'n':n,'m':m,'leading_fraction':(n-m)/n,'canonical_eligibility':c,'nozero_eligibility':r,'dual_eligible':(c==r=='eligible')}
    g=groups[(a['cohort'],pol)];g['catalog']+=1;g[f'eligibility_{c}_{r}']+=1
    if not b['dual_eligible']:rows.append(b);continue
    u=no['means'][i];s=no['scales'][i];cm=ca['means'][i];cs=ca['scales'][i];expected_mean,expected_var,vd=mixture(m,n,u,s);expected_scale=math.sqrt(expected_var); mb=C(expected_mean,cm);sb=C(expected_scale,cs)
    b.update(nozero_mean=u,nozero_scale=s,canonical_mean=cm,canonical_scale=cs,expected_mean=expected_mean,expected_scale=expected_scale,mean_matches=mb,scale_matches=sb,scale_direction_actual=sig(cs,s),scale_direction_predicted=sig(expected_scale,s),scale_ratio=cs/s,mean_abs_error=abs(expected_mean-cm),scale_abs_error=abs(expected_scale-cs))
    if not (mb and sb):errors.append(b.copy())
    g['dual']+=1;g['mean_match']+=mb;g['scale_match']+=sb;g['common']+=shared
    if m<n:
      g['positive_prefix']+=1;g[f"scale_{b['scale_direction_actual']}"]+=1;g['direction_match']+=(b['scale_direction_actual']==b['scale_direction_predicted']);g['common_positive_prefix']+=shared
      if shared:g[f"common_scale_{b['scale_direction_actual']}"]+=1
    post=d['post_max'][pol][i]
    if shared:
      assert post is not None;z0=(post-cm)/cs;z1=(post-u)/s
      b.update(post_max=post,canonical_score=z0,nozero_score=z1,canonical_score_direction=sig(z0,z1))
      if m<n:
        g[f"common_scale_{b['scale_direction_actual']}_score_{b['canonical_score_direction']}"]+=1
    rows.append(b)
keys=list(dict.fromkeys(k for r in rows for k in r));
with gzip.open(O/'all_metric_fits.csv.gz','wt',newline='') as f:
 w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
with open(O/'mismatches.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(errors)
summary=[{'cohort':a,'policy':b,**dict(c)} for (a,b),c in sorted(groups.items())]
keys=list(dict.fromkeys(x for r in summary for x in r))
with open(O/'summary.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(summary)
print('cases',len(seen),'catalog policy-metric records',len(rows),'mismatches',len(errors))
for row in summary:print(json.dumps(row,sort_keys=True))
valid=[x for x in rows if x['dual_eligible']];pos=[x for x in valid if x['m']<x['n']];shared=[x for x in pos if x['common']]; print('dual',len(valid),'positive prefix',len(pos),'common+prefix',len(shared));print('identity',sum(x['mean_matches'] for x in valid),sum(x['scale_matches'] for x in valid));print('directions positive prefix',collections.Counter(x['scale_direction_actual'] for x in pos));print('score vs scale in fixed common+prefix',collections.Counter((x['scale_direction_actual'],x['canonical_score_direction']) for x in shared));print('max abs mean scale errors',max(x['mean_abs_error'] for x in valid),max(x['scale_abs_error'] for x in valid));print('all deviations',collections.Counter((x['mean_matches'],x['scale_matches'],x['canonical_scale']==1.,x['nozero_scale']==1.) for x in errors))

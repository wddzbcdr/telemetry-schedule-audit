"""Independent reductions of archived tables. No network or raw trace execution.
Run python rebuild.py to verify the supplied outputs, or --out NEW_DIRECTORY.
"""
from pathlib import Path
import argparse, hashlib, io, json
import numpy as np
import pandas as pd
from scipy.stats import t

here = Path(__file__).resolve().parent
root = here.parent
B,C,D,E = [next(root.glob(x + '_*')) for x in 'BCDE']
inputs={}
def take(f):
    inputs[f.relative_to(root).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return f
def load(n,folder=E/'results'):
    return pd.read_csv(take(folder/n),keep_default_na=True)
def same(v,w):
    np.testing.assert_allclose(v,w,rtol=0,atol=1e-9)
outputs={}
def publish(name, items):
    df=pd.DataFrame(items)
    outputs[name+'.csv']=df.to_csv(index=False, float_format='%.12g',lineterminator='\n').encode()
def one(d):
    if len(d)!=1: raise ValueError('Expected exactly one result')
    return d.iloc[0]
def check(ok):
    if not ok:raise ValueError('Inconsistent input or paired key')
for line in take(E/'results/PLAN_AUDIT.sha256').read_text().splitlines():
    digest,name=line.split()
    check(hashlib.sha256(take((E/'code' if name.endswith('.py') else E)/name).read_bytes()).hexdigest()==digest)
# 1. Per-block opportunities. The trimmed 720 s window and the preceding 720 s
# each contain 45 complete blocks with the same opportunity count.
ref=load('S1_reference_matrix_90cases.csv',B)
trim=load('S18_complete_block_phase_summary.csv',B)
bud=[]
for h,sec,cut in [('full',721,720),('short60',60,48)]:
    for sched,sp,tp in [('RR','rr16','rr16r0'),('B','burst16p1','burst16p1')]:
        a=one(ref.query("method=='nsigma' and horizon==@h and policy==@sp"))
        b=one(trim.query("mode=='canonical' and stratum=='all' and horizon==@h and policy==@tp"))
        norm=int(b.opportunities*720/(720+cut))
        check(norm*(720+cut)==b.opportunities*720 and a.cases==b.n==90)
        for mode,seconds,allv,hits,obs in [('original',sec,a.planned_opportunities,a.AC_at1,a.sent_finite_values),('trim',cut,b.opportunities,b.AC1,b.observed)]:
            bud.append(dict(window=h,mode=mode,schedule=sched,post_s=seconds,planned=allv,pre=norm,post=allv-norm,observed=obs,hits=hits))
check(len({x['pre'] for x in bud})==1)
for x in bud:
    y=next(i for i in bud if i['post_s']==x['post_s'] and i['schedule']=='B')
    x['post_change_vs_B_pct']=100*(x['post']/y['post']-1)
publish('budget',bud)
elig=load('eligibility.csv.gz')
elig['task']=np.where(elig.fault.isin(['cpu','delay']),'ordering','reference')
check(not elig.duplicated(['case','method','horizon','policy','variant']).any())
kl=['case','method','horizon']
check(elig.groupby(kl).size().eq(6).all() and elig.groupby(kl).catalog.nunique().eq(1).all())
cat=[]
for k,x in elig.groupby(['task','method','horizon','variant','policy']):
    cat.append(dict(zip(['task','method','horizon','variant','policy'],k),n=len(x),own=(x.unrestricted_rank==1).sum(),common=(x['rank']==1).sum(),hits_lost=((x.unrestricted_rank==1)&(x['rank']!=1)).sum(),hits_gained=((x.unrestricted_rank!=1)&(x['rank']==1)).sum()))
publish('eligibility',cat)
publish('changed_hits',elig[(elig['rank']==1)!=(elig.unrestricted_rank==1)])
# 2. Pair the four scores within each case and phase before group resampling.
# Resample service totals within each (suite,system,fault) stratum.
def strata(d,score):
    x=d.assign(value=score).groupby(['suite','system','fault','service'],sort=True).value.sum()
    return [g.to_numpy() for _,g in x.groupby(level=[0,1,2],sort=True)]
def bootstrap(groups,n):
    rng=np.random.default_rng(20261225)
    draw=np.zeros(10000)
    for x in groups:
        draw+=x[rng.integers(len(x),size=(10000,len(x)))].sum(axis=1)
    return np.quantile(draw,[.025,.975])/(16*n)*100
ph=load('phase_calibration.csv.gz')
ps=load('phase_calibration_summary.csv')
ph['gap']=ph.stagger_rank.eq(1).astype(int)-ph.burst_rank.eq(1).astype(int)
check(ph[['stagger_rank','burst_rank']].notna().all().all())
check(not ph.duplicated(['comparison','case','phase','calibration']).any())
rows=[]
for comp in ['matched','reference']:
 for group in ['RE2','RE1','RE2 without tt','RE1 without tt','RE2 tt','RE1 tt']:
    s=group[:3].lower()
    d=ph[(ph.comparison==comp)&(ph.suite==s)]
    if 'without' in group:d=d[d.system!='tt']
    elif ' tt' in group:d=d[d.system=='tt']
    z=d.pivot(index=['suite','system','fault','service','case','phase'],columns='calibration',values='gap').reset_index()
    n=z.case.nunique()
    check(len(z)==16*n and not z.isna().any().any() and d.groupby(['case','phase']).catalog.nunique().eq(1).all())
    vary=(d.groupby('case').catalog.nunique()>1).sum()
    for cal in ['oracle','nozero','oracle_mean','oracle_scale']:
        sub=d[d.calibration==cal]
        a=one(ps[(ps.comparison==comp)&(ps.group==group)&(ps.calibration==cal)])
        base=one(ps[(ps.comparison==comp)&(ps.group==group)&(ps.calibration=='canonical')])
        diff=z[cal]-z.canonical
        lo,hi=bootstrap(strata(z,diff),n)
        v=[100*z.canonical.mean(),100*z[cal].mean(),100*diff.mean(),lo,hi]
        same(v,[base.gap_pp,a.gap_pp,-a.interaction_pp,-a.i_hi,-a.i_lo])
        same([(sub.stagger_rank==1).sum()/16,(sub.burst_rank==1).sum()/16],[a.stagger_mean,a.burst_mean])
        rows.append(dict(comparison=comp,group=group,n=n,control=cal,base_pp=v[0],control_pp=v[1],change_pp=v[2],lower=lo,upper=hi,variable_catalog_cases=vary,base_hit_gap=z.canonical.sum()/16,control_hit_gap=z[cal].sum()/16,base_A=base.stagger_mean,base_B=base.burst_mean,control_A=a.stagger_mean,control_B=a.burst_mean))
publish('calibration',rows)
# 3. Recompute the locally prespecified t intervals using case-phase indicators.
d=load('audit_cases.csv.gz')
d=d[(d.method=='nsigma')&(d.horizon=='full')&((d.suite=='re2')|(d.system=='sn'))].copy()
d['cohort']=np.where(d.suite=='re2','re2','eadro_sn')
d['hit']=d['rank'].eq(1).astype(int)
check(d['rank'].notna().equals(d.root_eligible))
check(not d.duplicated(['case','rotation','schedule','receiver','representation']).any())
pc=load('audit_comparisons.csv').query("A=='target' and method=='nsigma' and horizon=='full'")
ss=load('audit_sensitivity.csv')
outcomes=load('audit_outcomes.csv').query('primary==True')
u=load('audit_http.csv')
results=[];loss=[];point=[];bounds=[];wire=[];detail=[];margins=[]
for co in ['re2','eadro_sn']:
 x=d[d.cohort==co]
 n=x.case.nunique()
 check(n==(90 if co=='re2' else 36))
 for system,w in x[(x.receiver=='ample')&(x.representation=='zero')].groupby('system'):
    check(w.sent.eq(w.accepted).all())
    r=dict(cohort=co,system=system)
    for s,v in w.groupby('schedule'):
        check(len(v)==16*v.case.nunique() and v.depth.max()<100000)
        r[s]=int(v.depth.max())
        lim=x[(x.receiver=='queue64')&(x.representation=='zero')&(x.system==system)&(x.schedule==s)]
        check(((lim.sent>lim.accepted).any())==(r[s]>64))
    r['lower_inclusive']=r['target'];r['upper_inclusive']=r['burst']-1
    bounds.append(r)
 h=u[(u.suite=='re2') if co=='re2' else (u.system=='sn')]
 check(h[h.schedule.isin(['target','burst'])].shape[0]==2*n)
 for schedule in ['target','burst']:
    sent=h[h.schedule==schedule].set_index('case').sort_index()
    recv=x[(x.receiver=='queue64')&(x.representation=='zero')&(x.schedule==schedule)&(x.rotation==1)].set_index('case').sort_index()
    check(sent.index.equals(recv.index))
    same(sent[['sent','accepted64']].values,recv[['sent','accepted']].values)
 check(h.identical_to_model.all() and not h.duplicated(['case','schedule']).any())
 w=h.groupby('schedule')[['gets','posts','bytes']].sum()
 check(h.pivot(index='case',columns='schedule',values='gets').eval('target==burst').all())
 wire.append(dict(cohort=co,cases=n,rotation=1,GET_each=w.loc['target','gets'],B_POST=w.loc['burst','posts'],A_POST=w.loc['target','posts'],B_bytes=w.loc['burst','bytes'],A_bytes=w.loc['target','bytes'],increase_pct=100*(w.loc['target','bytes']/w.loc['burst','bytes']-1)))
 for rep in ['zero','nozero']:
    matched={}
    for rec in ['ample','queue64']:
        g=x[(x.representation==rep)&(x.receiver==rec)]
        def arm(s):
            v=g[g.schedule==s].sort_values(['case','rotation']).reset_index(drop=True)
            check(len(v)==16*n and v.groupby('case').rotation.nunique().eq(16).all())
            return v
        a,b=arm('target'),arm('burst')
        check(a[['case','rotation']].equals(b[['case','rotation']]))
        matched[rec]=b
        gap=a.hit-b.hit
        gs=strata(a,gap)
        df=sum(len(z)-1 for z in gs)
        se=np.sqrt(sum(len(z)*np.var(z,ddof=1) for z in gs))*100/len(a)
        mean=100*gap.mean()
        lo,hi=mean+t.ppf([.025,.975],df)*se
        by=gap.groupby(a.rotation).sum().mul(100/n)
        for rot,val in by.items():point.append(dict(cohort=co,receiver=rec,initial=rep,rotation=rot,pp=val))
        elig_a=a.root_eligible.mean()*100;elig_b=b.root_eligible.mean()*100
        joint=(a.root_eligible & b.root_eligible).mean()*100
        check(elig_a==100 and (a.sent==a.accepted).all())
        z=one(pc[(pc.cohort==co)&(pc.receiver==rec)&(pc.representation==rep)])
        y=one(ss[(ss.cohort==co)&(ss.receiver==rec)&(ss.representation==rep)])
        pooled=100*(1-b.accepted.sum()/b.sent.sum()); avg=100*(1-b.accepted/b.sent).mean()
        same([mean,lo,hi,by.min(),by.max(),elig_a,elig_b,a.hit.sum()/16,b.hit.sum()/16],[z.gap_pp,z.lo_pp,z.hi_pp,100*z.gap_min/n,100*z.gap_max/n,z.A_eligible,z.B_eligible,z.A_hits,z.B_hits])
        same([pooled,avg,(by.abs()>5).sum()],[y.B_lost_records_pct,y.B_lost_mean_pct,y.phases_beyond_5pp])
        # Secondary sensitivity: group different fault types from one service together.
        cluster=a.assign(delta=gap).groupby(['system','service']).delta.sum()
        layer=[j.to_numpy() for _,j in cluster.groupby(level=0)]
        sd=np.sqrt(sum(len(j)*np.var(j,ddof=1) for j in layer))*100/len(a)
        sl,sh=mean+t.ppf([.025,.975],len(cluster)-len(layer))*sd
        full=x[(x.schedule=='full')&(x.representation==rep)].hit
        check(len(full)==n)
        absent=b.groupby('case').root_eligible.mean().eq(0).sum()
        same([sl,sh,len(cluster),full.sum(),(gap==1).sum(),(gap==-1).sum(),absent],
             [y.service_lo_pp,y.service_hi_pp,y.clusters,y.full_hits,y.A_only,y.B_only,y.B_cases_target_never_rankable])
        check(bool(z.supported)==(min(elig_a,elig_b)>=95))
        results.append(dict(cohort=co,receiver=rec,initial=rep,n=n,groups=sum(map(len,gs)),strata=len(gs),df=df,distinct_targets=a[['system','service']].drop_duplicates().shape[0],service_lower=sl,service_upper=sh,full_hits=full.sum(),B_never_eligible=absent,phase_mean_pp=mean,low=lo,high=hi,phase_min=by.min(),phase_max=by.max(),beyond5=(by.abs()>5).sum(),A_only=(gap==1).sum(),B_only=(gap==-1).sum(),pairs=len(a),discord_pct=100*gap.ne(0).mean(),eligible_A=elig_a,eligible_B=elig_b,both=joint,A_hits=a.hit.sum()/16,B_hits=b.hit.sum()/16,B_record_loss_pct=pooled,B_mean_pair_loss_pct=avg,B_unrankable_pct=100-elig_b,B_sent=b.sent.sum(),B_accepted=b.accepted.sum()))
    # Fixed burst policy. Every row is paired across delivery conditions.
    a,b=matched['ample'],matched['queue64']
    check(a[['case','rotation']].equals(b[['case','rotation']]) and a.root_eligible.all() and a.sent.equals(b.sent))
    check((b[b.sent>b.accepted].system==('tt' if co=='re2' else 'sn')).all())
    was=a.hit.eq(1);now=b.hit.eq(1)
    gone=was & ~b.root_eligible
    fell=was & b.root_eligible & ~now
    gained=~was & now
    net=was.sum()-now.sum()
    check(net==gone.sum()+fell.sum()-gained.sum())
    loss.append(dict(cohort=co,initial=rep,N=len(a),hits_ample=was.sum(),hits_64=now.sum(),hit_lost_elig=gone.sum(),hit_lost_rank=fell.sum(),miss_to_hit=gained.sum(),net_loss=net,net_loss_pp=100*net/len(a),TT_eligible_cases=b[(b.system=='tt')&b.root_eligible].case.nunique()))
    tmp=a[['cohort','case','rotation','representation']].copy()
    tmp['ample_rank']=a['rank'];tmp['limited_rank']=b['rank'];tmp['limited_eligible']=b.root_eligible
    tmp['transition']=np.select([gone,fell,gained,now,~b.root_eligible],['hit_to_ineligible','hit_to_eligible_miss','miss_to_hit','hit_to_hit','miss_to_ineligible'],default='miss_to_eligible_miss')
    detail.append(tmp)
 for rec in ['ample','queue64']:
    rr=[i for i in results if i['cohort']==co and i['receiver']==rec]
    for margin in [5,3]:
        # This shortcut applies only to the observed intervals, each covering zero.
        if min(min(i['eligible_A'],i['eligible_B']) for i in rr)<95:out='UNSUPPORTED'
        else:
            check(len(rr)==2 and all(i['low']<=0<=i['high'] for i in rr))
            out='NO PRACTICAL DIFFERENCE' if all(-margin<=i['low'] and i['high']<=margin for i in rr) else 'INCONCLUSIVE'
        if margin==5:check(out==one(outcomes[(outcomes.cohort==co)&(outcomes.receiver==rec)]).outcome)
        margins.append(dict(cohort=co,receiver=rec,margin=margin,outcome=out))
for name,obj in [('performance',results),('phases',point),('transitions',loss),('transition_pairs',pd.concat(detail)),('capacity',bounds),('transport',wire),('margins',margins)]:publish(name,obj)
# 4. Check auxiliary diagnoses and the archived driver statement.
meta=json.loads(take(D/'S49_catalog_mechanism_summary.json').read_text())
w=pd.DataFrame(meta['full_canonical_winner_prefix']).query("view=='small'")
publish('metric_winners',w)
c=load('circa_90.csv');g=load('input_geometry.csv')
j=c.merge(g,on=['case','system','fault','policy'],validate='one_to_one')
check(len(j)==270)
j['deficient']=j['rank']<j['columns']
publish('circa',j.groupby(['policy','status','deficient']).size().rename('count').reset_index())
check(((j.status=='valid')&j.deficient).sum()==20)
log=take(E/'results/repaired_driver.log').read_text()
check('service/score audit conditions 14 root_rank_diff 0 score mismatch details 7' in log and 'Full pipeline complete with original expected aggregate SHA checks' in log)
# 5. Additional cross-checks for fixed-window and secondary results.
lost=elig.groupby(kl).root_metrics_lost.any()
check(len(lost)==648 and lost.sum()==270 and elig['rank'].notna().all())
ex=elig.query("case=='re2ob_currencyservice_socket_1' and method=='nsigma' and horizon=='full' and variant=='canonical'")
check(len(ex)==2 and ex.unrestricted_rank.eq(1).all())
check(ex.set_index('policy')['rank'].to_dict()=={'rr16':6,'burst16p1':5})
fixed=load('S22_calibration_summary.csv',C).query("scope=='all' and horizon=='full'")
fixed=fixed.pivot(index='policy',columns='mode',values='AC1')
same(fixed.loc[['rr16','burst16p1','full'],['policy_canonical_pre','oracle_full_pre','policy_nozero_pre']].values,
     [[132,143,143],[147,143,142],[140,140,141]])
baro=pd.DataFrame(json.loads(take(E/'results/baro_end_to_end.json').read_text()))
check(len(baro)==18 and baro.first_cp_delta_s.notna().sum()==8 and not baro.joint_success.any())
views=load('S49_view_summary.csv',D).query("method=='baro' and policy=='full' and variant=='canonical'")
same(views.pivot(index='system',columns='view',values='top1').loc[['ss','tt'],['small','shared','medium']].values,
     [[0,30,40],[0,8,25]])
sn=load('eadro_trim_check.csv').query("system=='sn'")
check(len(sn)==36 and sn.trimmed_fault_seconds.eq(112).all() and sn.untrimmed_fault_seconds.eq(120).all())
for variant in ('zero','nozero'):
    check(sn['untrimmed_rank_'+variant].eq(1).sum()==24 and sn['trimmed_rank_'+variant].eq(1).sum()==23)
outputs['source_sha256.txt']=''.join(h+'  '+f+'\n' for f,h in sorted(inputs.items())).encode()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out',type=Path,help='Write a new results directory instead of verifying')
args=parser.parse_args()
if args.out:
    args.out.mkdir(parents=True,exist_ok=False)
    for name,body in outputs.items():(args.out/name).write_bytes(body)
else:
    for name,body in outputs.items():
        expected=here/'results'/name
        if name.endswith('.txt'):check(body==expected.read_bytes())
        else:pd.testing.assert_frame_equal(pd.read_csv(io.BytesIO(body)),pd.read_csv(expected),check_dtype=False,rtol=1e-9,atol=1e-9)
print('PASS:',len(outputs),'outputs;',len(inputs),'source files. No raw replay.')

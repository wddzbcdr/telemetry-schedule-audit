"""Posthoc descriptive grouped sensitivity intervals; not population inference."""
import pandas as pd,numpy as np,json
from pathlib import Path
R=Path(__file__).resolve().parent; d=pd.read_csv(R/'case_results.csv')
assert len(d)==2520 and d.status.eq('ok').all()
rng=np.random.default_rng(20261224)
res={}
for (h,m),u in d.groupby(['horizon','method']):
    idx=u[u.policy=='full'].set_index('case').sort_index()
    assert len(idx)==90
    strata=[]
    for _,s in idx.groupby(['system','fault']):
        groups=[idx.index.get_indexer(g.index) for _,g in s.groupby('root_cause_service')]
        assert len(groups)==5 and all(len(g)==3 for g in groups)
        strata.append(np.array(groups))
    draw=np.concatenate([g[rng.integers(0,5,size=(5000,5),endpoint=False)].reshape(5000,15) for g in strata],axis=1)
    assert draw.shape==(5000,90)
    pairs=[(p,'full') for p in u.policy.unique() if p!='full']+[(f'rr{p}',f'burst{p}p{q}') for p in (4,16) for q in (1,p//2)]
    for p,b in pairs:
        a=u[u.policy==p].set_index('case').loc[idx.index]
        z=u[u.policy==b].set_index('case').loc[idx.index]
        delta=a.top1.astype(int).to_numpy()-z.top1.astype(int).to_numpy()
        dm=a.reciprocal_rank.to_numpy()-z.reciprocal_rank.to_numpy()
        ra=a.root_rank.fillna(np.inf).to_numpy(); rz=z.root_rank.fillna(np.inf).to_numpy()
        acboot=delta[draw].mean(axis=1); mrrboot=dm[draw].mean(axis=1)
        res['|'.join((h,m,p,b))]={'AC1_delta':float(delta.mean()),'AC1_cluster_sensitivity_interval_95':np.quantile(acboot,[.025,.975]).tolist(),'MRR_delta':float(dm.mean()),'MRR_cluster_sensitivity_interval_95':np.quantile(mrrboot,[.025,.975]).tolist(),'rank_worse':int((ra>rz).sum()),'rank_better':int((ra<rz).sum()),'rank_equal':int((ra==rz).sum()),'top1_losses':int((delta==-1).sum()),'top1_gains':int((delta==1).sum()),'record_fraction_ratio':float(a.sent_count.sum()/z.sent_count.sum()),'opportunity_ratio':float(a.opportunities.sum()/z.opportunities.sum())}
(R/'paired_analysis.json').write_text(json.dumps(res,indent=2,sort_keys=True)+'\n')

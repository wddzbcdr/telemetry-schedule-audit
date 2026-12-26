#!/usr/bin/env python3
"""Independent re-implementation of Table 7 (and the catalog-view control) from raw MetricSifter CSVs.

Written only from the method description in Sections 3.1-3.3; it does not import any study script.
Usage: python independent_table7_from_raw.py <dir with ss-small.tar.bz2 tt-small.tar.bz2 ss-medium.tar.bz2 tt-medium.tar.bz2> [out.csv]
Archives: https://github.com/ai4sre/metricsifter/releases/tag/data-v1.0.0
"""
import sys, tarfile, io, json, hashlib
import numpy as np, pandas as pd
D = sys.argv[1].rstrip('/')
SHA = {'ss-small':'70bbd3f95529b1cd7a6cef3324f2eb73e9621e4af48bee5f207887a77189de36','tt-small':'10fd0253ac2cfacb594fac3e53aa30dce95a098f23337d59993cb63e24c8e228',
       'ss-medium':'f722de849ac245e532c6b1e8eb06a307f3ea33bb896d1e83b212f54b83a34d20','tt-medium':'8fac3de745858cf24bc77d888b53272f9549eaa2e2a0e49e95895b3d3e304a80'}
P = 4
def load(name):
    p = f'{D}/{name}.tar.bz2'; assert hashlib.sha256(open(p,'rb').read()).hexdigest() == SHA[name], 'hash mismatch ' + name
    m, s = {}, {}
    with tarfile.open(p) as t:
        for e in t:
            if not e.isfile(): continue
            k = '/'.join(e.name.split('/')[-4:-1])
            if e.name.endswith('/metrics.csv'): m[k] = pd.read_csv(io.BytesIO(t.extractfile(e).read()), index_col=0)
            elif e.name.endswith('/data_spec.json'): s[k] = json.loads(t.extractfile(e).read())
    return {k: (m[k], s[k]['fault_component']) for k in m}
def schedules(n, cols):
    k = len(cols); c = k // P; order = np.argsort(np.array(cols), kind='stable'); out = {'full': np.ones((n, k), bool)}
    rr = np.zeros((n, k), bool); b1 = rr.copy(); b2 = rr.copy()
    for t in range(n):
        b, w = divmod(t, P); start = (b*P*c) % k
        sel = order[[(start + i) % k for i in range(P*c)]]
        rr[t, sel[w*c:(w+1)*c]] = True
        if w == 1: b1[t, sel] = True
        if w == 2: b2[t, sel] = True
    for x in (b1, b2): assert (rr.reshape(-1, P, k).sum(1) == x.reshape(-1, P, k).sum(1)).all()
    return {**out, 'rr4': rr, 'burst4p1': b1, 'burst4p2': b2}
def score_col(a, b, robust):
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) < 2 or len(b) < 2 or a.min() == a.max() or b.min() == b.max(): return None
    if robust: c = np.median(a); s = np.subtract(*np.percentile(a, [75, 25]))
    else: c = a.mean(); s = np.sqrt(((a-c)**2).mean())
    eps = np.finfo(float).eps                       # scikit-learn zero-scale handling
    if robust: s = 1.0 if s < 10*eps else s
    else: s = 1.0 if s*s <= len(a)*eps*s*s + (len(a)*c*eps)**2 or s < 10*eps else s
    return (b.max() - c) / s
def component(col): return col.split('-', 1)[1].split('_')[0]
rows = []
for name in SHA:
    sysn, view = name.split('-')
    for case, (f, root) in sorted(load(name).items()):
        x = f.to_numpy(float); cols = list(f.columns); assert len(x) == 180 and np.isfinite(x).all()
        for pol, mk in schedules(len(x), cols).items():
            obs = np.where(mk, x, np.nan); car = pd.DataFrame(obs).ffill().to_numpy(); can = np.where(np.isnan(car), 0.0, car)
            for var, m in (('canonical', can), ('carry_nozero', car), ('observed_only', obs)):
                for meth, bound in [(q, z) for q in ('nsigma', 'baro') for z in ((159, 160, 161) if view == 'small' else (160,))]:
                    sc = [(j, score_col(m[:bound, j], m[bound:, j], meth == 'baro')) for j in range(len(cols))]
                    sc = sorted([(j, s) for j, s in sc if s is not None], key=lambda z: -z[1])
                    comp = list(dict.fromkeys(component(cols[j]) for j, _ in sc))
                    r = comp.index(root) + 1 if root in comp else None
                    rows.append(dict(boundary=bound, system=sysn, view=view, case=case, policy=pol, variant=var, method=meth, rank=r, top1=r == 1, rr=1/r if r else 0.))
R = pd.DataFrame(rows); T = R.groupby(['boundary','system','view','method','variant','policy']).agg(N=('case','size'), top1=('top1','sum'), MRR=('rr','mean')).reset_index()
if len(sys.argv) > 2: T.to_csv(sys.argv[2], index=False)
print(T[(T.boundary==160)&(T['view']=='small')&(T.method=='nsigma')].pivot_table(index=['system','variant'], columns='policy', values=['top1','MRR']).round(3).to_string())

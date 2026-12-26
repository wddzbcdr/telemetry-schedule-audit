#!/usr/bin/env python3
"""Recompute the quantitative statements of the manuscript from the supplementary evidence.

Usage:  python verify_manuscript_claims.py <Supplementary_Appendices directory> [report.csv]
Needs:  Python 3.10+, numpy, pandas. Offline. Reads only; writes the optional CSV report.

Level R = recomputed here from per-case rows.  Level T = compared with an archived aggregate table.
Level A = algebraic consistency check of printed values.
This is a machine check. It is not a statement that any person has verified the work.
"""
import sys, io, json, glob, zipfile, gzip, os
import numpy as np, pandas as pd

S = sys.argv[1].rstrip('/')
OUT = []
def one(p):
    g = sorted(glob.glob(os.path.join(S, p)))
    if not g: raise SystemExit('missing ' + p)
    return g[0]
def csv(p, **k): return pd.read_csv(one(p), **k)
def js(p): return json.load(open(one(p)))
def zmember(zp, suffix):
    z = zipfile.ZipFile(one(zp)); n = [x for x in z.namelist() if x == suffix or x.endswith('/' + suffix)]
    n = [x for x in n if x.count('/') == min(y.count('/') for y in n)]
    if len(n) != 1: raise SystemExit(f'{suffix}: {n}')
    return z.read(n[0])
def zcsv(zp, suffix): return pd.read_csv(io.BytesIO(zmember(zp, suffix)))
def zjs(zp, suffix): return json.loads(zmember(zp, suffix))
def ck(sec, claim, paper, actual, src, lvl='R', tol=0.0):
    p = paper if isinstance(paper, (tuple, list)) else (paper,)
    a = actual if isinstance(actual, (tuple, list)) else (actual,)
    try: ok = len(p) == len(a) and all((x == y) if isinstance(x, (str, bool)) else abs(float(x) - float(y)) <= tol + 1e-9 for x, y in zip(p, a))
    except Exception: ok = False
    OUT.append(dict(section=sec, claim=claim, manuscript=' / '.join(map(str, p)),
                    recomputed=' / '.join(str(round(float(y), 6)) if not isinstance(y, (str, bool)) else str(y) for y in a),
                    level=lvl, source=src, result='PASS' if ok else 'FAIL'))

PZ = 'A_*/primary_raw_to_table_source_and_recipes.zip'
def off(d, f): return zcsv(PZ, f'offline/{d}/{f}')
B, A, C, D = 'B_*/', 'A_*/', 'C_*/', 'D_*/'

# ---------- Section 5.1, Table 3 ----------
h = off('rca_rank_heldout90_v1', 'case_results.csv')
S3 = csv(B + 'S3_per_case_reference_results.csv')
def ac(d, col='top1', **k):
    q = d
    for c, v in k.items(): q = q[q[c] == v]
    return q
T3 = {('nsigma','full'):(76,75,83,82),('nsigma','short60'):(83,84,86,86),('baro','full'):(30,31,32,32),('baro','short60'):(62,62,63,62)}
for (m, hz), v in T3.items():
    got = tuple(int(ac(S3, method=m, horizon=hz, policy=p).top1.sum()) for p in ('full','rr16','burst16p1','burst16p8'))
    ck('Table 3', f'{m} {hz}: Full/Stagger16/Burst1/Burst8 of 90', v, got, 'S3 per-case rows')
q = {p: ac(h, method='nsigma', horizon='full', policy=p).set_index('case') for p in ('full','rr16','burst16p1')}
ck('5.1', 'N-sigma AC1 75/90 vs 83/90', (75, 83), (q['rr16'].top1.sum(), q['burst16p1'].top1.sum()), 'core per-case rows')
ck('5.1', 'AC1 contrast -8.89 pp', -8.89, 100*(q['rr16'].top1.mean()-q['burst16p1'].top1.mean()), 'core per-case rows', tol=.005)
ck('5.1', 'MRR contrast -0.0435', -0.0435, q['rr16'].reciprocal_rank.mean()-q['burst16p1'].reciprocal_rank.mean(), 'core per-case rows', tol=5e-5)
def boot(hz, pairs_wanted):
    res = {}
    rng = np.random.default_rng(20261224)
    for (hh, m), u in S3.groupby(['horizon', 'method']):
        idx = u[u.policy == 'full'].set_index('case').sort_index(); st = []
        for _, s in idx.groupby(['system', 'fault']):
            st.append(np.array([idx.index.get_indexer(g.index) for _, g in s.groupby('root_cause_service')]))
        draw = np.concatenate([g[rng.integers(0, 5, size=(5000, 5), endpoint=False)].reshape(5000, 15) for g in st], axis=1)
        a = u[u.policy == 'rr16'].set_index('case').loc[idx.index]; z = u[u.policy == 'burst16p1'].set_index('case').loc[idx.index]
        d = a.top1.astype(int).to_numpy() - z.top1.astype(int).to_numpy()
        res[(hh, m)] = 100*np.quantile(d[draw].mean(axis=1), [.025, .975])
    return res
bt = boot(None, None)
ck('5.1', 'grouped bootstrap interval, full window (-14.44, -3.33)', (-14.44, -3.33), tuple(bt[('full','nsigma')]), 'rerun, seed 20261224', tol=.01)
ck('5.1', 'grouped bootstrap interval, 60 s (-7.78, +3.33)', (-7.78, 3.33), tuple(bt[('short60','nsigma')]), 'rerun, seed 20261224', tol=.01)
F, R1, B1 = (q[p].top1.astype(bool) for p in ('full','rr16','burst16p1'))
R1, B1 = R1.loc[F.index], B1.loc[F.index]
ck('5.1', 'Stagger16 retains 68, gains 7; phase 1 retains 74, gains 9', (68,7,74,9), (sum(F&R1), sum(~F&R1), sum(F&B1), sum(~F&B1)), 'core per-case rows')
x = {p: ac(S3, method='baro', horizon='short60', policy=p).set_index('case').top1.astype(bool) for p in ('rr16','burst16p8')}
y = x['burst16p8'].loc[x['rr16'].index]
ck('5.1', 'BARO 60 s stagger vs burst8: 62 = 62, 3 lost, 3 gained', (62,62,3,3), (x['rr16'].sum(), y.sum(), sum(~x['rr16']&y), sum(x['rr16']&~y)), 'S3 per-case rows')
dd = q['rr16'][(R1 != B1).reindex(q['rr16'].index)]
ck('5.1', 'TrainTicket SOCKET holds 5 of 8 difference cases', (8,5), (len(dd), sum((dd.system=='tt')&(dd.fault=='socket'))), 'core per-case rows')
t = lambda p,f: int(ac(h, method='nsigma', horizon='full', policy=p, system='tt', fault=f).top1.sum())
ck('5.1', 'TrainTicket DISK all 15 correct, full and staggered', (15,15), (t('full','disk'), t('rr16','disk')), 'core per-case rows')
c9 = off('rca_phase_complete90_v1', 'case_results.csv')
cc = lambda p, hz='full', m='canonical': c9[(c9.policy==p)&(c9.horizon==hz)&(c9['mode']==m)]
rrn = 'rr16r0' if 'rr16r0' in set(c9.policy) else 'rr16'
ck('5.1', 'complete-block opportunities 1,311,840 each', (1311840,1311840), (cc(rrn).opportunities.sum(), cc('burst16p1').opportunities.sum()), 'core complete-block rows')
ck('5.1', 'finite observations 1,303,600 and 1,303,522', (1303600,1303522), (cc(rrn).observed.sum(), cc('burst16p1').observed.sum()), 'core complete-block rows')
ck('5.1', 'peak 23 vs 368 (16-fold)', (23,368,16), (cc(rrn).peak_opportunities.max(), cc('burst16p1').peak_opportunities.max(), cc('burst16p1').peak_opportunities.max()/cc(rrn).peak_opportunities.max()), 'core complete-block rows')
ck('5.1', 'complete-block N-sigma 75/83', (75,83), (cc(rrn).top1.sum(), cc('burst16p1').top1.sum()), 'core complete-block rows')

# ---------- 5.2, Table 4 ----------
i9 = off('rca_imputation_v1', 'case_results.csv')
i7 = off('rca_order_imputation_v1', 'case_results.csv')
def pair(d, a, b, hz, m):
    k = d[(d.horizon==hz)&(d['mode']==m)&((d.method=='nsigma') if 'method' in d else True)]
    a = k[k.policy==a].set_index('case'); b = k[k.policy==b].set_index('case').loc[a.index]
    ta, tb = a.top1.astype(bool), b.top1.astype(bool)
    return dict(a=int(ta.sum()), b=int(tb.sum()), joint=int((ta&tb).sum()), ao=int((ta&~tb).sum()), bo=int((~ta&tb).sum()), same=int((a['rank'].fillna(-1)==b['rank'].fillna(-1)).sum()), ma=a.mrr.mean(), mb=b.mrr.mean())
for m, v, mr, j in (('canonical',(75,83),(.9090,.9525),(75,0,8,81)),('carry_nozero',(78,79),(.9161,.9244),(77,1,2,85)),('observed_only',(77,78),(.9106,.9183),(76,1,2,84))):
    p = pair(i9,'rr16','burst16p1','full',m)
    ck('Table 4', f'{m}: Stagger16/Burst1 AC1', v, (p['a'],p['b']), 'core per-case rows')
    ck('Table 4', f'{m}: MRR', mr, (p['ma'],p['mb']), 'core per-case rows', tol=5.1e-5)
    ck('5.2', f'{m}: joint / stagger-only / burst-only / same rank', j, (p['joint'],p['ao'],p['bo'],p['same']), 'core per-case rows')
for m, v in (('canonical',(84,86)),('carry_nozero',(84,82)),('observed_only',(84,82))):
    p = pair(i9,'rr16','burst16p1','short60',m); ck('5.2', f'60 s {m}', v, (p['a'],p['b']), 'core per-case rows')
tt = i9[(i9.system=='tt')&(i9.fault=='socket')]
for m, v in (('canonical',(8,13)),('carry_nozero',(11,10)),('observed_only',(10,10))):
    p = pair(tt,'rr16','burst16p1','full',m); ck('5.2', f'TrainTicket SOCKET {m} of 15', v, (p['a'],p['b']), 'core per-case rows')
pk = csv(A + 'figure_generation/data/metric_peaks.csv')
g = pk[(pk.case=='re2tt_ts-route-service_socket_3')&(pk.policy=='rr16')]
tg = g[(g.role=='target')&(g.is_policy_best_target)].iloc[0]; ot = g[(g.role=='other')&(g.is_policy_best_other)].iloc[0]
fu = pk[(pk.case=='re2tt_ts-route-service_socket_3')&(pk.policy=='full')&(pk.metric==tg.metric)].iloc[0]
ck('Fig. 1 / 5.2', 'post maximum 56.938 ms (stagger and full)', (56.938,56.938), (1e3*tg.post_dense_max, 1e3*fu.post_dense_max), 'metric_peaks.csv', 'T', .0006)
ck('Fig. 1 / 5.2', 'normal SD 0.030 -> 0.394 ms; 11 missing steps', (.030,.394,11), (1e3*tg.normal_no_leading_scale, 1e3*tg.normal_dense_scale, tg.normal_leading_unobserved_seconds), 'metric_peaks.csv', 'T', .0006)
ck('Fig. 1 / 5.2', 'scores 136.5, 1,812, competitor 335.92', (136.5,1812,335.92), (tg.peak_score, tg.post_score_no_leading_zero, ot.peak_score), 'metric_peaks.csv', 'T', .5)
n_, m_ = 720, 720-11; r_ = m_/n_; mu = tg.normal_dense_mean/r_; s2 = tg.normal_no_leading_scale**2
ck('Eq. (1)', 'Eq. (1) reproduces the padded SD in the Fig. 1 case (ms)', round(1e3*tg.normal_dense_scale,6), 1e3*np.sqrt(r_*s2 + r_*(1-r_)*mu**2), 'metric_peaks.csv + Eq. (1)', 'A', 1e-5)
rs = np.random.default_rng(7); worst = 0
for _ in range(2000):
    n = rs.integers(5, 400); m = rs.integers(2, n); v = rs.normal(rs.uniform(-9, 9), rs.uniform(.01, 5), m); r = m/n
    pad = np.r_[np.zeros(n-m), v]; worst = max(worst, abs(pad.mean()-r*v.mean()), abs(pad.var()-(r*v.var()+r*(1-r)*v.mean()**2)))
ck('Eq. (1)', 'Eq. (1) holds on 2,000 random windows (max abs error)', 0, worst, 'synthetic', 'A', 1e-9)

# ---------- 5.2 phase sweep ----------
ph = off('rca_phase_sweep90_v1', 'case_results.csv')
ck('5.2', '17,820 configurations in each phase campaign', (17820,17820), (len(ph), len(c9)), 'core phase rows')
def contrasts(d, hz, m):
    k = d[(d.horizon==hz)&(d['mode']==m)]; s = k.groupby(['family','phase']).top1.sum()
    rr, bu = s['rr'], s['burst']; return float(np.mean(rr[0.0]-bu)), float(np.mean(rr-bu))
for m, v in (('canonical',(-7.19,-2.56)),('carry_nozero',(-.94,.25)),('observed_only',(-1.81,-.06))):
    ck('5.2', f'{m}: mean contrast fixed stagger / phase-matched', v, contrasts(ph,'full',m), 'core phase rows', tol=.0051)
    ck('5.2', f'{m}: same after complete-block truncation', v, contrasts(c9,'full',m), 'core complete-block rows', tol=.0051)
ck('5.2', '48 s matched means -0.875, 0, +0.50', (-.875,0,.5), tuple(contrasts(c9,'short60',m)[1] for m in ('canonical','carry_nozero','observed_only')), 'core complete-block rows', tol=1e-6)
def varying(m):
    k = ph[(ph.horizon=='full')&(ph['mode']==m)&(ph.family=='rr')]; return int((k.groupby('case').top1.nunique()>1).sum())
ck('5.2', 'cases whose top-1 varies across rotations 29 / 5 / 6', (29,5,6), tuple(varying(m) for m in ('canonical','carry_nozero','observed_only')), 'core phase rows')
red = c9[c9.policy!='full'].groupby(['policy','horizon','mode']).opportunities.sum().unstack('horizon')
ck('5.2', 'equalized opportunities 1,311,840 / 699,648 for every reduced policy', (1311840,1311840,699648,699648), (red.full.min(), red.full.max(), red.short60.min(), red.short60.max()), 'core complete-block rows')
ck('5.2', 'one unrankable root in the 48 s window (minimum per policy)', 1, int(c9[(c9.horizon=='short60')&(c9.root_rank.isna())].case.nunique()), 'core complete-block rows')

# ---------- 5.3 ----------
def cnt(d, p, hz, m): k = d[(d.policy==p)&(d.horizon==hz)&(d['mode']==m)&(d.method=='nsigma')]; return int(k.top1.sum())
hp = [p for p in i7.policy.unique()]
hsh = [p for p in hp if 'hash' in p][0]
ck('5.3', '72 cases full: balanced/sorted/hash/burst1/burst8/full', (67,58,64,65,66,64), tuple(cnt(i7,p,'full','canonical') for p in ('balanced16','rr16',hsh,'burst16p1','burst16p8','full')), 'core per-case rows')
ck('5.3', '60 s balanced 67 vs sorted 59', (67,59), (cnt(i7,'balanced16','short60','canonical'), cnt(i7,'rr16','short60','canonical')), 'core per-case rows')
o7 = off('rca_order_v1','case_results.csv'); oo = lambda p: o7[(o7.policy==p)&(o7.horizon=='full')&(o7.method=='nsigma')].sent_count.sum()
ck('5.3', 'balanced/sorted observed ratio 1.000033', 1.000033, oo('balanced16')/oo('rr16'), 'core per-case rows', tol=6e-7)
def st(s,f,p): k=i7[(i7.system==s)&(i7.fault==f)]; return cnt(k,p,'full','canonical')
ck('5.3', 'TT CPU 8->11, TT DELAY 5->12, SS DELAY 10->9', (8,11,5,12,10,9), (st('tt','cpu','rr16'),st('tt','cpu','balanced16'),st('tt','delay','rr16'),st('tt','delay','balanced16'),st('ss','delay','rr16'),st('ss','delay','balanced16')), 'core per-case rows')
for m, v, w in (('canonical',(57,10,1,60),None),('carry_nozero',(63,1,2,68),(64,65)),('observed_only',(64,1,1,69),(65,65))):
    p = pair(i7,'balanced16','rr16','full',m); ck('5.3', f'{m}: joint/balanced-only/sorted-only/same rank', v, (p['joint'],p['ao'],p['bo'],p['same']), 'core per-case rows')
    if w: ck('5.3', f'{m}: balanced vs sorted', w, (p['a'],p['b']), 'core per-case rows')
    if m!='canonical': p=pair(i7,'balanced16','rr16','short60',m); ck('5.3', f'60 s {m}: 65 vs 65', (65,65), (p['a'],p['b']), 'core per-case rows')

# ---------- 5.4 ----------
cal = off('rca_calibration_oracle162_v1','case_results.csv')
cs = lambda p,m,hz='full',c=None: int(cal[(cal.policy==p)&(cal['mode']==m)&(cal.horizon==hz)&((cal.cohort==c) if c else True)].top1.sum())
M = ('policy_canonical_pre','oracle_full_pre','policy_nozero_pre')
ck('5.4.1', '3,888 conditions; 324 case-horizons with the root retained', (3888,324), (len(cal), cal[cal.root_common].drop_duplicates(['case','horizon']).shape[0]), 'core calibration rows')
ck('Table 5', 'RR16 132/143/143', (132,143,143), tuple(cs('rr16',m) for m in M), 'core calibration rows')
ck('Table 5', 'Burst1 147/143/142', (147,143,142), tuple(cs('burst16p1',m) for m in M), 'core calibration rows')
ck('5.4.1', '90-case 74/82 -> 78/79', (74,82,78,79), (cs('rr16',M[0],c='disk_socket'),cs('burst16p1',M[0],c='disk_socket'),cs('rr16',M[1],c='disk_socket'),cs('burst16p1',M[1],c='disk_socket')), 'core calibration rows')
ck('5.4.1', '72-case 58/65 -> 65/64', (58,65,65,64), (cs('rr16',M[0],c='cpu_delay'),cs('burst16p1',M[0],c='cpu_delay'),cs('rr16',M[1],c='cpu_delay'),cs('burst16p1',M[1],c='cpu_delay')), 'core calibration rows')
ck('5.4.1', '60 s 142/148 -> 149/143 (oracle and no-zero)', (142,148,149,143,149,143), tuple(cs(p,m,'short60') for m in M for p in ('rr16','burst16p1')), 'core calibration rows')
u = cal[(cal['mode']==M[0])&(cal.policy=='full')].groupby('horizon')[['common_keys','source_keys']].sum(); fr = 100*u.common_keys/u.source_keys
ck('5.4.1', 'metric slots kept 83.2% full, 76.2% short', (83.2,76.2), (fr['full'],fr['short60']), 'core calibration rows', tol=.051)
v = cal[(cal['mode']==M[0])&(cal.horizon=='full')&(cal.policy!='full')].groupby('policy')[['post_max_equal_full','target_post_max_equal_full','common_keys','common_target_keys']].sum()
e1 = 100*v.post_max_equal_full/v.common_keys; e2 = 100*v.target_post_max_equal_full/v.common_target_keys
ck('5.4.1', 'post maxima equal to full: 56-58% of metrics, 49-51% of targets', (56,58,49,51), (round(e1.min()),round(e1.max()),round(e2.min()),round(e2.max())), 'core calibration rows')
ck('5.4.1', '27 effective-scale exceptions', (27,27), (js(C+'S37_verified_counts.json')['counts']['guard_exception'], len(csv(C+'S37_mismatches.csv'))), 'S37', 'T')
P = csv(C+'S39_paired_policy_summary.csv')
def s39(sc,a,b,hz,stt,el='all_common_',m='canonical'):
    r=P[(P.scope==sc)&(P.a_policy==a)&(P.b_policy==b)&(P.horizon==hz)&(P.state==stt)&(P.eligibility==el)&(P['mode']==m)].iloc[0]; return int(r.a_AC1),int(r.b_AC1)
for sc,a,b,v in (('disk_socket','rr16','burst16p1',(77,83,77,78,84,87,84,83)),('cpu_delay','rr16','burst16p1',(54,65,65,64,56,65,66,62)),('cpu_delay','balanced16','rr16',(68,54,64,65,68,56,66,66))):
    ck('Table 6', f'{sc} {a}/{b}: full cold, full warm, 60 s cold, 60 s warm', v, sum((s39(sc,a,b,hz,stt) for hz in ('full','short60') for stt in ('cold','warm')),()), 'S39', 'T')
ck('5.4.2', 'unrestricted: 78/84->77/78, 54/65->64/63, 68/54->64/64', (78,84,77,78,54,65,64,63,68,54,64,64), sum((s39(sc,a,b,'full',stt,'unrestricted') for sc,a,b in (('disk_socket','rr16','burst16p1'),('cpu_delay','rr16','burst16p1'),('cpu_delay','balanced16','rr16')) for stt in ('cold','warm')),()), 'S39', 'T')
W = csv(C+'S39_paired_state_summary.csv')
def ws(sc,p,el): r=W[(W.scope==sc)&(W.policy==p)&(W.horizon=='full')&(W['mode']=='canonical')&(W.eligibility==el)].iloc[0]; return int(r.b_AC1),int(r.a_AC1),int(r.gained),int(r.lost)
ck('5.4.2', '72-case RR16 within-policy: 54->65, +14/-3', (54,65,14,3), ws('cpu_delay','rr16','within_common_'), 'S39', 'T')
ck('5.4.2', '90-case phase 1 common: 83->78, +1/-6', (83,78,1,6), ws('disk_socket','burst16p1','all_common_'), 'S39', 'T')
K = csv(C+'S39_coverage_summary.csv'); kk=lambda sc,p: K[(K.scope==sc)&(K.policy==p)&(K.horizon=='full')].iloc[0]
ck('5.4.2', 'pre-roll 57,640/58,304 and 46,048/46,464', (57640,58304,46048,46464), (kk('disk_socket','rr16').total_pre_roll_actual,kk('disk_socket','rr16').total_pre_roll_opportunities,kk('cpu_delay','rr16').total_pre_roll_actual,kk('cpu_delay','rr16').total_pre_roll_opportunities), 'S39', 'T')
ck('5.4.2', 'undefined cutoff cells 14,465->148, 11,555->99', (14465,148,11555,99), (kk('disk_socket','rr16').total_cold_undefined_at_cutoff,kk('disk_socket','rr16').total_warm_undefined_at_cutoff,kk('cpu_delay','rr16').total_cold_undefined_at_cutoff,kk('cpu_delay','rr16').total_warm_undefined_at_cutoff), 'S39', 'T')
au = js(C+'S39_audit.json'); ck('5.4.2', '5,760 configurations; 44/36 of 1,440 post arrays differ', (5760,44,36,1440), (au['conditions'],au['post_carry_diff_cases'],au['post_canonical_diff_cases'],au['coverage_conditions']), 'S39', 'T')
E = csv(C+'S39_post_equal_subset.csv'); ee=lambda co,a,s: E[(E.cohort==co)&(E.a_policy==a)&(E.horizon=='full')&(E['mode']=='canonical')&(E.state==s)].iloc[0]
ck('5.4.2', 'equal-post subset 76/82->76/77 (88), 66/52->63/64 (70)', (76,82,76,77,88,66,52,63,64,70), (*[ee('disk_socket','rr16','cold')[c] for c in('a_AC1','b_AC1')],*[ee('disk_socket','rr16','warm')[c] for c in('a_AC1','b_AC1','n')],*[ee('cpu_delay','balanced16','cold')[c] for c in('a_AC1','b_AC1')],*[ee('cpu_delay','balanced16','warm')[c] for c in('a_AC1','b_AC1','n')]), 'S39', 'T')
Q = csv(C+'S40_paired_policy_summary.csv'); qq=lambda sc,a,b,m: tuple(int(z) for z in Q[(Q.scope==sc)&(Q.a_policy==a)&(Q.b_policy==b)&(Q.horizon=='full')&(Q['mode']==m)&(Q.eligibility=='all_common_')].iloc[0][['a_AC1','b_AC1']])
ck('5.4.3', 'card-style 74/82->78/79 and 67/58->65/65', (74,82,78,79,67,58,65,65), qq('disk_socket','rr16','burst16p1','canonical')+qq('disk_socket','rr16','burst16p1','card_full_trace')+qq('cpu_delay','balanced16','rr16','canonical')+qq('cpu_delay','balanced16','rr16','card_full_trace'), 'S40', 'T')
ck('5.4.3', '3,600 conditions', 3600, js(C+'S40_audit.json')['conditions'], 'S40', 'T')
O = csv(C+'S42_pooled_sampled_descriptive.csv').set_index(['transform','mode'])
ck('5.4.4', '1,116 records; minus 148/70/19; plus 11/0/0; doubling 0 rank changes', (1116,148,70,19,11,0,0,0), (O.loc[('minus','canonical'),'cases'],*[O.loc[('minus',m),'fixed_top1_changed'] for m in('canonical','nozero','shifted_sentinel')],*[O.loc[('plus',m),'fixed_top1_changed'] for m in('canonical','nozero','shifted_sentinel')],sum(O.loc[('double',m),'fixed_rank_changed'] for m in('canonical','nozero','shifted_sentinel'))), 'S42', 'T')

# ---------- 6.1, Tables 7 ----------
G = csv(D+'S44_grand_common_summary.csv'); gg=lambda hz,me,m,p: int(G[(G.horizon==hz)&(G.method==me)&(G['mode']==m)&(G.policy==p)].iloc[0].top1)
fa,fn='fixed_actual_canonical','fixed_actual_nozero'
ck('6.1', 'RE1 full: RR/B1 277/299 -> 266/265; B8 309->268', (277,299,266,265,309,268), (gg('full','nsigma',fa,'rr16'),gg('full','nsigma',fa,'burst16p1'),gg('full','nsigma',fn,'rr16'),gg('full','nsigma',fn,'burst16p1'),gg('full','nsigma',fa,'burst16p8'),gg('full','nsigma',fn,'burst16p8')), 'S44', 'T')
ck('6.1', '60 s 290/317 -> 294/303; RobustScaler 270/268 -> 275/267', (290,317,294,303,270,268,275,267), (gg('short60','nsigma',fa,'rr16'),gg('short60','nsigma',fa,'burst16p1'),gg('short60','nsigma',fn,'rr16'),gg('short60','nsigma',fn,'burst16p1'),gg('full','baro',fa,'rr16'),gg('full','baro',fa,'burst16p1'),gg('full','baro',fn,'rr16'),gg('full','baro',fn,'burst16p1')), 'S44', 'T')
ck('6.1', 'metric slots 37,186 full / 33,956 short; 375 cases', (37186,33956,375), (G[G.horizon=='full'].common_keys.iloc[0],G[G.horizon=='short60'].common_keys.iloc[0],G.N.iloc[0]), 'S44', 'T')
X = csv(D+'S44_grand_paired_summary.csv'); xx=lambda m: X[(X.horizon=='full')&(X.method=='nsigma')&(X['mode']==m)&(X.pair=='rr16__burst16p1')].iloc[0]
ck('6.1', 'exclusive wins 21/43 -> 14/13; equal rank 281 -> 318', (21,43,14,13,281,318), (xx(fa).rr_only,xx(fa).burst_only,xx(fn).rr_only,xx(fn).burst_only,xx(fa).equal_root_rank,xx(fn).equal_root_rank), 'S44', 'T')
Y = csv(D+'S44_grouped_bootstrap_grand.csv'); yy=lambda c: Y[(Y.horizon=='full')&(Y.method=='nsigma')&(Y.branch=='fixed_actual')&(Y.pair=='rr16__burst16p1')&(Y.contrast==c)].iloc[0]
ck('6.1', 'intervals -22 (-11.47,-0.53), +1 (-2.40,+2.93), -23 (-12.00,-0.53)', (-22,-11.47,-.53,1,-2.40,2.93,-23,-12.0,-.53), sum(((yy(c).count_difference,100*yy(c).bootstrap_lo,100*yy(c).bootstrap_hi) for c in('canonical_delta','nozero_delta','interaction')),()), 'S44', 'T', .0051)
Z = csv(D+'S44_system_sensitivity_grand.csv'); zz=lambda s,rg,hz='full': Z[(Z.horizon==hz)&(Z.method=='nsigma')&(Z.branch=='fixed_actual')&(Z.pair=='rr16__burst16p1')&(Z.system==s)&(Z.region==rg)].iloc[0]
ck('6.1', 'system gaps OB +2, SS +5, TT -29', (2,5,-29), tuple(zz(s,'system_only').canonical_delta for s in('ob','ss','tt')), 'S44', 'T')
ck('6.1', 'without TT: +7/250; interaction +2.0 pp full, +3.2 pp short', (7,2.0,3.2), (zz('tt','leave_out_system').canonical_delta,100*zz('tt','leave_out_system').interaction/250,100*zz('tt','leave_out_system','short60').interaction/250), 'S44', 'T')
L = csv(D+'S47_leave_group_summary.csv'); L=L[(L.horizon=='full')&(L.method=='nsigma')].set_index('omission')
ck('6.1', 'interaction negative for all fault and 75 group omissions', (True,True,75), (bool(L.loc['fault','max_pp']<0),bool(L.loc['system_fault_target','max_pp']<0),int(L.loc['system_fault_target','groups'])), 'S47', 'T')
V = csv(D+'S49_view_summary.csv'); vv=lambda s,w,me,m,p: V[(V.system==s)&(V['view']==w)&(V.method==me)&(V.variant==m)&(V.policy==p)].iloc[0]
T7={('ss','canonical'):(.513,21,.497,20,.419,12,.416,11),('ss','carry_nozero'):(.513,21,.428,14,.379,5,.435,14),('ss','observed_only'):(.513,21,.428,14,.379,5,.435,14),('tt','canonical'):(.537,10,.642,16,.351,3,.338,3),('tt','carry_nozero'):(.537,10,.539,11,.512,10,.557,11),('tt','observed_only'):(.537,10,.555,12,.532,11,.573,12)}
for (s,m),v in T7.items(): ck('Table 7', f'{s} {m}: Full, Stagger4, Burst p1, Burst p2 (MRR, correct)', v, sum(((vv(s,'small','nsigma',m,p).MRR,vv(s,'small','nsigma',m,p).top1) for p in('full','rr4','burst4p1','burst4p2')),()), 'S49', 'T', .00051)
ck('6.1', 'BARO-style small view 0 hits for every policy and variant', 0, V[(V['view']=='small')&(V.method=='baro')].top1.sum(), 'S49', 'T')
ck('6.1', 'BARO-style full: small 0/0, shared 30/8, medium 40/25', (0,0,30,8,40,25), tuple(vv(s,w,'baro','canonical','full').top1 for w in('small','shared','medium') for s in('ss','tt')), 'S49', 'T')
ck('6.1', 'TT phase 2: small 16/3->11/11; medium 35/35->39/39', (16,3,11,11,35,35,39,39), tuple(vv('tt',w,'nsigma',m,p).top1 for w in('small','medium') for m in('canonical','carry_nozero') for p in('rr4','burst4p2')), 'S49', 'T')
s48=js(D+'S48_summary.json')['all']; ck('6.1', '122 descriptors; 4,133,520 cells; 0 mismatch', (122,4133520,0), (s48['cases'],s48['cells'],s48['mismatch_cases']), 'S48', 'T')
wn={(r['system'],r['view'],r['method'],r['prefix']):r['cases'] for r in js(D+'S49_catalog_mechanism_summary.json')['full_canonical_winner_prefix']}
ck('6.1', 'node-prefixed winners 77/80 and 39/42', (77,39), (wn[('ss','small','baro','n-')],wn[('tt','small','baro','n-')]), 'S49', 'T')

# ---------- Table 8 ----------
ez=[r for r in js(D+'S27_ease_aggregate72.json') if r['system']=='ALL']; ez={(r['policy'],r['horizon']):r['AC1_count'] for r in ez}
ck('Table 8', 'EASE full 63 for all four; short 41 / 13 / 20 / 18', (63,63,63,63,41,13,20,18), tuple(ez[(p,'full600')] for p in('full','rr16','burst16p1','burst16p8'))+tuple(ez[(p,'short60')] for p in('full','rr16','burst16p1','burst16p8')), 'S27', 'T')
J=csv(D+'S19_llm_summary.csv'); jj=lambda p: int(J[(J.stratum=='all')&(J.horizon=='full')&(J.method=='nsigma')&(J['mode']=='canonical')&(J.policy==p)].iloc[0].AC1)
J2=csv(D+'S24_llm_complete_summary.csv'); j2=lambda p: int(J2[(J2.stratum=='all')&(J2.horizon=='full')&(J2.method=='nsigma')&(J2['mode']=='canonical')&(J2.policy==p)].iloc[0].AC1)
ck('Table 8', 'GPU inference RR4 86 vs 68 -> 69 vs 68', (86,68,69,68), (jj('rr4'),jj('burst4p1'),j2('rr4r0'),j2('burst4p1')), 'S19 + S24', 'T')
ck('Table 8', 'period-16 observed-only 1,440 empty', 1440, J[(J.stratum=='all')&(J['mode']=='observed_only')&(J.policy.isin(['rr16','burst16p1','burst16p8']))].empty.sum() if not isinstance(J.empty,bool) else J[(J.stratum=='all')&(J['mode']=='observed_only')&(J.policy.isin(['rr16','burst16p1','burst16p8']))]['empty'].sum(), 'S19', 'T')
lp=csv(B+'S36_verified_live_summary.csv'); ck('Table 8 / 7.1', '8 runs, 896 reads, 0 deadline misses', (8,896,0), (len(lp),lp.actual_reads.sum(),lp.deadline_misses.sum()), 'S36', 'T')
rc=csv(B+'S36_rate_comparison.csv'); ck('Table 8', 'perturbed process highest in all live runs', True, bool(rc[rc.source=='live'].target_strict_highest.all()), 'S36', 'T')
s46={(r['run'],r['policy'],r['horizon'],r['representation']):r['ranks'][0] for r in js(B+'S46_summary.json') if r['ranker']=='nsigma'}
ck('Table 8', 'loopback middle-delay sorted RR4 rank 2 -> 1', (2,1), (s46[('middle_delay','rr4_sorted','post16','canonical')],s46[('middle_delay','rr4_sorted','post16','carry_nozero')]), 'S46', 'T')

# ---------- 6.2, 6.3, Fig. 5, Table 9 ----------
CZ='D_*/*circa*.zip'; LZ='D_*/*lingam*.zip'; BZ='D_*/*[bB][aA][rR][oO]*.zip'
a9=pd.DataFrame(zjs(CZ,'input_audit90.json'))
ck('6.2', '360 matrices from 90 cases, key multisets matched', (360,90,True), (len(a9),a9.case.nunique(),bool(a9.paired_complete_key_multiset_verified.all())), 'input_audit90 rows')
nr=[c for c in a9 if 'rank' in c.lower() or 'distinct' in c.lower()]
can=a9[a9.state=='canonical']
S9=zjs(CZ,'input_audit90_summary.json')
def fcol(*k): 
    c=[c for c in a9 if all(x in c.lower() for x in k)]; return c[0] if c else None
dc=fcol('distinct'); 
mn=lambda p,c,f: getattr(can[can.policy==p][c],f)()
ck('6.2', 'distinct vectors 1,318-1,440 vs 87-91', (1318,1440,87,91), (mn('rr16',dc,'min'),mn('rr16',dc,'max'),mn('burst16p1',dc,'min'),mn('burst16p1',dc,'max')), 'input_audit90 rows')
rk=[c for c in a9 if 'numeric' in c.lower() and 'rank' in c.lower() and 'defic' not in c.lower()]; 
if rk:
    r=rk[0]; keyc=[c for c in a9 if c in('dense_keys','numeric_keys','valid_keys','finite_nonconstant_keys','varying_keys')]
ck('6.2', 'numerically rank deficient 59/90 vs 90/90', (59,90), (S9['all|rr16|canonical']['numeric_rank_deficient'],S9['all|burst16p1|canonical']['numeric_rank_deficient']), 'input_audit90 summary', 'T')
ck('6.2', 'distinct-row bound: 30 burst (all TT), 0 staggered', (30,30,0), (S9['all|burst16p1|canonical']['structural_bound_deficient'],S9['tt|burst16p1|canonical']['structural_bound_deficient'],S9['all|rr16|canonical']['structural_bound_deficient']), 'input_audit90 summary', 'T')
nz=a9[a9.state=='carry_nozero']; ck('6.2', 'no-zero arms contain NaN in 90/90 for both policies', (90,90), tuple(int((nz[nz.policy==p].nan_remaining>0).sum()) for p in('rr16','burst16p1')), 'input_audit90 rows')
lr=pd.DataFrame(zjs(LZ,'results.json')); vc=lr.groupby(['variant','status']).size()
ck('6.2 / Table 9', 'ICA-LiNGAM 48 calls: 24 ranks, 12 NaN errors, 12 timeouts', (48,24,12,12), (len(lr),(lr.status=='ok').sum(),(lr.status=='error').sum(),(lr.status=='timeout').sum()), 'LiNGAM result rows')
ok=lr[lr.status=='ok']; co=ok[ok.variant=='cutoff_cold'].set_index(['case','policy']).root_rank; wa=ok[ok.variant=='cutoff_warm'].set_index(['case','policy']).root_rank; jn=co.index.intersection(wa.index)
rv=0
for c in {i[0] for i in jn}:
    d1=co[(c,'rr16')]-co[(c,'burst16p1')]; d2=wa[(c,'rr16')]-wa[(c,'burst16p1')]; rv+= d1*d2<0
ck('6.2 / Table 9', '8 valid cold/warm pairs, 6 rank changes, top-1 0->1, 2 of 4 reversals', (8,6,0,1,2,4), (len(jn),int((co[jn]!=wa[jn]).sum()),int((co[jn]==1).sum()),int((wa[jn]==1).sum()),rv,len({i[0] for i in jn})), 'LiNGAM result rows')
cr=zjs(CZ,'results.json')
cr=pd.DataFrame(cr if isinstance(cr,list) else cr.get('results',cr)); vcol='state' if 'state' in cr else 'variant'
cc_=cr[cr[vcol]=='canonical']; cn=cr[cr[vcol]!='canonical']
ck('6.2 / Table 9', 'CIRCA 24 calls: 5 singular, 7 timeouts, 12 NaN errors, 0 ranks', (24,5,7,12,0), (len(cr),(cc_.status=='error').sum(),(cc_.status=='timeout').sum(),(cn.status=='error').sum(),(cr.status=='ok').sum()), 'CIRCA result rows')
bp=zjs(BZ,'baro_pilot_summary.json'); ck('6.3', 'BARO probe 18 conditions: 8 change points, 10 endpoint-only, 0 joint success', (18,8,10,0), (len(bp),sum(x['first_cp_delta_s'] is not None for x in bp),sum(x['first_cp_delta_s'] is None for x in bp),sum(x['joint_success'] for x in bp)), 'BARO pilot rows')
rs=np.random.default_rng(3); bad=0
for _ in range(300):
    d=rs.integers(3,30); qn=rs.integers(2,20); base=rs.normal(size=(qn,d)); m=base[rs.integers(0,qn,rs.integers(qn,120))]; bad+= np.linalg.matrix_rank(m-m.mean(0))>min(len(m)-1,d,len(np.unique(m,axis=0))-1)
ck('6.2', 'rank bound min(n-1, d, q-1) violated in 300 random matrices', 0, bad, 'synthetic', 'A')
bad=0
for _ in range(200):
    d=rs.integers(3,30); z=rs.normal(size=(rs.integers(2,d+1),d)); Sg=np.cov(z,rowvar=False); lam=rs.uniform(.01,1); bad+= np.linalg.eigvalsh((1-lam)*Sg+lam*.5*np.eye(d)).min()<=0
ck('6.2', 'shrinkage (1-l)S + l t I positive definite, failures in 200', 0, bad, 'synthetic', 'A')

# ---------- 7.1, Table 11 ----------
n2=csv(B+'S12_native256_verified_summary.csv'); byt=n2[['acquisition_request_bytes','acquisition_response_bytes','emission_request_bytes','emission_response_bytes']].sum(axis=1)
nb=lambda p: byt[n2.policy==p].iloc[0]
ck('7.1 / Table 11', 'two-hop bytes 898,126 vs 763,050; +17.70%', (898126,763050,17.70), (nb('rr16'),nb('burst16p1'),100*(nb('rr16')/nb('burst16p1')-1)), 'S12 run rows', tol=.005)
f=lambda p,c: n2[n2.policy==p][c]
ck('7.1 / Table 11', 'peak 22 vs 352; 5,632 opportunities; 256 vs 16 requests', (22,352,5632,5632,256,16), (f('rr16','peak_actual_arrival_records').max(),f('burst16p1','peak_actual_arrival_records').max(),f('rr16','opportunities').max(),f('burst16p1','opportunities').max(),f('rr16','acquisition_requests').max(),f('burst16p1','emission_requests').max()), 'S12 run rows')
ck('Table 11', 'process CPU 5.70, 6.29 vs 3.95, 4.33 s', (5.70,6.29,3.95,4.33), tuple(f('rr16','process_cpu_ns')/1e9)+tuple(f('burst16p1','process_cpu_ns')/1e9), 'S12 run rows', tol=.0051)
b=0; pkb=0
for _ in range(90): b=max(0,b+368-23); pkb=max(pkb,b); b=max(0,b-23*15)
ck('7.1', 'ideal queue backlog 345, cleared inside the 16-step block', (345,0), (pkb,b), 'recomputed recurrence', 'A')
lv=pd.DataFrame(js(B+'management_quantification/data/live_summary.json')); mon=lv[lv.policy!='idle']; lvx=lambda t,p,c: lv[(lv.target==t)&(lv.policy==p)].iloc[0][c]
ck('7.1', '480 client requests, 0 errors; 480 acquisitions; 478 finite; 0 misses', (480,0,480,478,0), (lv.workload_slots.sum(),lv.workload_errors.sum(),mon.records.sum(),mon.finite.sum(),mon.bin_deadline_miss.sum()), 'live_summary run rows')
ck('7.1 / Table 11', 'live peak 3 vs 12', (3,12), (mon[mon.policy=='rr4'].peak_finite.max(),mon[mon.policy=='burst4'].peak_finite.max()), 'live_summary run rows')
ck('Table 11', 'live bytes RR 22,747/22,726, burst 22,755/22,749', (22747,22726,22755,22749), tuple(lvx(t,p,'http_request_bytes')+lvx(t,p,'http_response_bytes') for p in('rr4','burst4') for t in('middle','leaf')), 'live_summary run rows')
ck('Table 11', 'metric-request CPU 55.06/63.04 vs 33.51/34.82 ms', (55.06,63.04,33.51,34.82), tuple(lvx(t,p,'collector_metric_cpu_ms') for p in('rr4','burst4') for t in('middle','leaf')), 'live_summary run rows', tol=.0051)
rr_=lvx('middle','burst4','rank_results'); ck('7.1', 'middle-burst rank 1 cold-zero, 2 no-zero, 2 warm', (1,2,2), (rr_['cold_canonical']['target_rank'],rr_['cold_nozero']['target_rank'],rr_['warm_canonical']['target_rank']), 'live_summary run rows')
dg=js(A+'direction_screen/decision_gate_results.json'); txt=json.dumps(dg)
ck('7.2', 'direction screen 22 comparisons: 8 reversals, 2 ties, 12 consistent', (22,8,2,12), (txt.count('sign reversal')+txt.count('tie in at least')+txt.count('consistently ahead'),txt.count('sign reversal'),txt.count('tie in at least'),txt.count('consistently ahead')), 'direction_screen', 'T')

# ---------- 7.3 ----------
U=csv(B+'S43_marker_sensitivity_paired_summary.csv'); r=U[(U.cohort=='disk_socket')&(U.horizon=='full')&(U.offset==30)&(U['mode']=='nozero')&(U.pair=='rr16__burst16p1')]
ck('7.3', '30 s late cutoff no-zero gap 63/69', True, bool(((r.a_top1==63)&(r.b_top1==69)).any()), 'S43', 'T')
sv=js(B+'S43_root_support_verification.json')['summary'][1]; ck('7.3', 'no eligible target metric in 88/720 short windows', (88,720), (sv['post_target_unusable'],sv['policy_case']), 'S43', 'T')
pr=csv(D+'S45_summary.csv').set_index('mode').loc['earlier_prior_uniform_ties']; ck('7.3', 'target-frequency baseline AC@1 0.170, Avg@5 0.511', (.170,.511), (pr.top1,pr.Avg5), 'S45', 'T', .00051)

# ---------- further statements ----------
a_=csv(B+'S14_phase_paired.csv'); b_=csv(B+'S18_complete_block_paired_phases.csv'); m2=a_.merge(b_,on=['stratum','horizon','mode','kind','phase'],suffixes=('_o','_c')); m2=m2[m2.horizon=='full']
ck('5.2','full-window top-1 contrasts unchanged after truncation; MRR shifts in 12 of 672 rows',(672,12,0),(len(m2),(abs(m2.delta_MRR_o-m2.delta_MRR_c)>1e-12).sum(),(m2.delta_AC1_o!=m2.delta_AC1_c).sum()),'S14 + S18','T')
bu=csv(A+'plot_sources/burn16_summary.csv'); bz=lambda p,hz: bu[(bu.stratum=='all')&(bu.method=='nsigma')&(bu.horizon==hz)&(bu.policy==p)].iloc[0]
ck('5.3','16 s cutoff: full 62 vs 64, 60 s 63 vs 63',(62,64,63,63),(bz('balanced16','full').AC1_burn,bz('rr16','full').AC1_burn,bz('balanced16','short60').AC1_burn,bz('rr16','short60').AC1_burn),'plot_sources/burn16_summary.csv','T')
ck('5.3','keys unobserved at t=16: 771 in 70, 404 in 62, 118 in 27 cases',(771,70,404,62,118,27),sum(((bz(p,'full').remaining_unobserved_keys_sum,bz(p,'full').cases_remaining_unobserved) for p in('balanced16','rr16','full')),()),'plot_sources/burn16_summary.csv','T')
im=csv(A+'plot_sources/imputation72_summary.csv'); ib=lambda p: im[(im.stratum=='all')&(im.method=='baro')&(im['mode']=='canonical')&(im.horizon=='short60')&(im.policy==p)].iloc[0].AC1
ck('5.3','BARO 60 s: sorted 55, balanced 54',(55,54),(ib('rr16'),ib('balanced16')),'plot_sources/imputation72_summary.csv','T')
s4=js(C+'S40_mechanism_verification.json'); ck('5.4.3','121,680 normal cells from post-marker values; 102,960 beyond horizon; 720 short records; 845 memberships, 0 eligible',(121680,102960,720,845,0),(s4['totals']['full']['card_full_normal_from_post_marker_cells'],s4['short_beyond_horizon_sourced_cells'],s4['identical_short_card_rank_vectors'],s4['first_post_marker_metric_condition_checks'],s4['eligible_post_marker_first_keys']),'S40','T')
gx={(r['transform'],r['mode']):r for r in js(C+'S42_independent_verification.json')['pooled_sampled_guard_exclusion']}
ck('5.4.4','guard keys excluded: 130 literal-zero changes, 0 rank changes in both controls',(130,0,0),(gx[('minus','canonical')]['guardfree_top1_changed'],gx[('minus','nozero')]['guardfree_rank_changed'],gx[('minus','shifted_sentinel')]['guardfree_rank_changed']),'S42','T')
ck('5.4.4','17,280 conditions',17280,162*0+int(csv(C+'S42_summary.csv').cases.sum()),'S42','T')
rd=can.assign(d=can.correlation_numerical_rank<can.correlation_dimension); ck('6.2 / Table 9','rank deficiency recounted per matrix: 59 staggered, 90 burst',(59,90),(rd[rd.policy=='rr16'].d.sum(),rd[rd.policy=='burst16p1'].d.sum()),'input_audit90 rows')
bd=np.minimum(np.minimum(1439,can.correlation_dimension),can.distinct_dense_rows-1); ck('6.2','measured rank never exceeds min(n-1, d, q-1)',0,int((can.correlation_numerical_rank>bd).sum()),'input_audit90 rows')
sm=csv(B+'S43_marker_small_offsets_paired_summary.csv'); sm=sm[(sm.cohort=='disk_socket')&(sm.horizon=='full')&(sm.pair=='rr16__burst16p1')&(sm.scope=='shifted_window')]
ck('7.3','+/-3 s cutoffs keep the full-window pattern (canonical gap -8, no-zero gap within 2)',(True,True),(bool((sm[sm['mode']=='canonical'].rank_ordered_delta==-8).all()),bool((sm[sm['mode']=='nozero'].rank_ordered_delta.abs()<=2).all())),'S43','T')

z5=csv(D+'S50_rank_restriction_summary.csv'); z5=z5[(z5.native=='small')&(z5.policy=='full')]; ck('6.1','small-view order restricted to shared keys reproduces all 732 shared-view target ranks',(732,732),(z5.N.sum(),z5.restricted_shared_rank_equal.sum()),'S50','T')

R = pd.DataFrame(OUT); 
if len(sys.argv) > 2: R.to_csv(sys.argv[2], index=False)
print(R.groupby(['level','result']).size().to_string()); bad = R[R.result!='PASS']
print(f'{len(R)} checks, {len(R)-len(bad)} pass, {len(bad)} fail')
if len(bad): print(bad.to_string())
sys.exit(1 if len(bad) else 0)

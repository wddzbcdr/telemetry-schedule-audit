import json,csv,pathlib,statistics,collections,sys
base=pathlib.Path(sys.argv[1]); read=lambda p:json.loads(p.read_text())
summary=read(base/'runs/summary.json'); rows=list(csv.DictReader(open(base/'verified_live_summary.csv'))); rank=list(csv.DictReader(open(base/'rate_comparison.csv')))
assert len(summary)==len(rows)==8 and len(rank)==16
check=0; total=0; max_lag=0
for m in summary:
  d=base/'runs'/f"{m['rep']}_{m['policy']}"; q=read(d/'collector.json'); start=m['start_ns']; group=collections.defaultdict(list); completions=collections.Counter(); blocks=collections.Counter(); assigned=[f'proc{i:02d}' for i in range(8)]
  expected=256 if m['policy']=='full' else 64
  assert len(q['rows'])==expected; total+=len(q['rows']); check+=1
  assert m['cleanup_all_children_reaped'] and not any(m['worker_exits']) and m['collector_exit']==0
  for x in q['rows']:
    t=x['tick'];j=int(x['group'][4:]); pol=m['policy']; b,e=x['read_begin_ns'],x['read_end_ns'];
    assert not x['error'] and start+t*10**9<=b<=e<start+(t+1)*10**9;check+=1
    if pol=='rr4':assert j//2==t%4
    if pol.startswith('burst4p'):assert t%4==int(pol[-1])
    check+=1
    completions[(e-start)//10**9]+=1;blocks[(t//4,x['group'])]+=1
    group[x['group']].append(((b+e)/2/10**9-start/10**9,x['utime_ticks']+x['stime_ticks']))
  assert len(blocks)==64 and set(blocks.values())=={4 if m['policy']=='full' else 1};check+=1
  peak=max(completions.values());assert peak==(2 if m['policy']=='rr4' else 8);check+=1
  ref=next(r for r in rows if int(r['rep'])==m['rep'] and r['policy']==m['policy'])
  assert int(ref['actual_reads'])==expected and int(ref['actual_completion_peak'])==peak;check+=2
  max_lag=max(max_lag,float(ref['tick_lag_max_ms']))
  if m['policy']=='full':policies=['full','rr4','burst4p1','burst4p2']
  else:policies=[m['policy']]
  for pol in policies:
    deltas={}
    for g,obs in group.items():
      if m['policy']=='full' and pol!='full':
        keep=(int(g[4:])//2 if pol=='rr4' else int(pol[-1]));obs=[o for o in obs if int(o[0])%4==keep]
      norm=[];hot=[]
      for (t,x),(u,y) in zip(obs,obs[1:]):
        if 0<=t<u<12:a=norm
        elif 12<=t<u<28:a=hot
        else:continue
        a.append((y-x)/100/(u-t))
      assert norm and hot;deltas[g]=statistics.median(hot)-statistics.median(norm)
    assert max(deltas,key=deltas.get)==m['target'] and deltas[m['target']]>max(v for g,v in deltas.items() if g!=m['target']);check+=1
    source='live' if pol==m['policy'] else 'offline_mask_same_full_run'
    r=next(r for r in rank if r['source']==source and int(r['rep'])==m['rep'] and r['policy']==pol)
    assert abs(float(r['target_delta'])-deltas[m['target']])<1e-9;check+=1
assert total==896
print(f'Independent direct log check: {check} assertions, {total} reads, 8 independent live conditions and 6 distinct reduced offline masks on 2 full conditions; all target medians strongest. Max tick lag across live conditions {max_lag:.3f} ms. No evidence of a superiority in this simple CPU-duty experiment.')

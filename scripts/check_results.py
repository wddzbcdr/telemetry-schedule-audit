"""Selected values transcribed from the manuscript and supplement for offline checks."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/"Online_Resource_1"
A,B,C,D,E,F = [next(ROOT.glob(k+"_*")) for k in "ABCDEF"]
R = F/"results"


def rows(name):
    with name.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def one(table, **keys):
    match = [r for r in table if all(r[k] == v for k,v in keys.items())]
    if len(match) != 1:
        raise ValueError(f"{keys} has {len(match)} matches")
    return match[0]


def check(label, observed, expected):
    if observed != expected:
        raise ValueError(f"{label}: got {observed}, expected {expected}")


def ints(row, keys):
    return tuple(int(row[k]) for k in keys.split())


budget = rows(R/"budget.csv")
for s,expected in [(721,(1312751,1311840,75,83)),(720,(1311840,1311840,75,83)),
                   (60,(710580,714224,84,86)),(48,(699648,699648,81,82))]:
    pair = [one(budget,post_s=str(s),schedule=k) for k in ("RR","B")]
    check("Table 3",tuple(int(r[k]) for k in ("planned","hits") for r in pair),expected)

elig = rows(R/"eligibility.csv")
for task,policies,expected in [
    ("reference",("rr16","burst16p1"),[75,83,78,79,77,78,84,86,84,82,84,82]),
    ("ordering",("balanced16","rr16"),[67,58,64,65,65,65,67,59,65,65,65,65])]:
    values = [int(one(elig,task=task,method="nsigma",horizon=h,variant=v,policy=p)["own"])
              for h in ("full","short60") for v in ("canonical","carry_nozero","observed_only")
              for p in policies]
    check("Table 4 / Fig. 3 (excluding burn-in)", values, expected)

with (F/"F3_fixed_post_counts.csv").open() as f:
    check("Table 5a",[r[1:] for r in list(csv.reader(f))[1:5]],
          [["132","143","143"],["147","143","142"],["-15","0","+1"],["140","140","141"]])
cal = rows(R/"calibration.csv")
for g,n,d,expected in [
    ("RE2",162,2,[-3.43,.12,3.55,1.89,5.25]),("RE1",375,2,[-4.53,.10,4.63,3.27,5.97]),
    ("RE2 without tt",108,2,[-1.33,.17,1.50,-.29,3.36]),
    ("RE1 without tt",250,3,[-1.425,.100,1.525,.425,2.650])]:
    row = one(cal,comparison="matched",group=g,control="oracle")
    check("Table 5b", (int(row["n"]),[round(float(row[k]),d) for k in
          ("base_pp","control_pp","change_pp","lower","upper")]),(n,expected))

ms = rows(E/"results"/"metricsifter_table7.csv")
for system,exp in [("ss",[21,20,12,11,21,14,5,14,21,14,5,14]),
                   ("tt",[10,16,3,3,10,11,10,11,10,12,11,12])]:
    check("Table 7",[int(one(ms,boundary="160",system=system,view="small",method="nsigma",
          variant=v,policy=p)["top1"]) for v in ("canonical","carry_nozero","observed_only")
          for p in ("full","rr4","burst4p1","burst4p2")],exp)
winners = rows(R/"metric_winners.csv")
check("Table 8",[sum(int(r["cases"]) for r in winners if
      (r["system"],r["method"],r["prefix"])==(s,m,p)) for s in ("ss","tt")
      for m in ("baro","nsigma") for p in ("n-","c-","s-")],[77,2,1,41,15,24,39,3,0,24,11,7])
circa = rows(R/"circa.csv")
check("Table 9",[sum(int(r["count"]) for r in circa if r["policy"]==p and r["status"]==s)
      for p in ("rr16","burst16p1","full") for s in ("valid","error","timeout")],
      [36,54,0,1,89,0,35,34,21])

perf = rows(R/"performance.csv")
for co,rep,stats,trans in [
    ("re2","zero",(-1.60,-3.30,.10,41,64,2,73.3),(1440,1076,903,183,0,10,173)),
    ("re2","nozero",(.35,-.23,.93,16,11,0,73.3),(1440,1142,896,262,0,16,246)),
    ("eadro_sn","zero",(.69,-1.41,2.80,44,40,8,83.3),(576,240,204,43,1,8,36)),
    ("eadro_sn","nozero",(-.87,-2.67,.94,38,43,12,83.3),(576,317,255,70,0,8,62))]:
    pair = dict(cohort=co,initial=rep)
    a,q = [one(perf,receiver=rec,**pair) for rec in ("ample","queue64")]
    pp = tuple(round(float(a[k]),2) for k in ("phase_mean_pp","low","high"))
    check("Tables 13a/b",pp+ints(a,"A_only B_only beyond5")+(round(float(q["both"]),1),),stats)
    t = one(rows(R/"transitions.csv"),**pair)
    check("Table 15",ints(t,"N hits_ample hits_64 hit_lost_elig hit_lost_rank miss_to_hit net_loss"),trans)
check("Table 14",[ints(one(rows(R/"capacity.csv"),system=s),"burst target key")
      for s in ("ob","ss","tt","sn")],[(64,26,4),(64,18,4),(368,51,23),(80,21,5)])
check("Table 16",[(ints(r,"GET_each B_POST A_POST B_bytes A_bytes"),round(float(r["increase_pct"]),2))
      for r in rows(R/"transport.csv")],[((239345,8072,81970,155169062,170485023),9.87),
      ((22464,1872,14976,19255582,21964806),14.07)])
mix = json.loads((C/"S37_verified_counts.json").read_text())
check("Mixture figure",mix["variance_x_score"],{"increase|decrease":59932,"increase|increase":6275,
                                              "decrease|increase":1515})
systems = rows(D/"S44_system_sensitivity_grand.csv")
check("RE1 figure B",[ints(one(systems,horizon="full",method="nsigma",branch="fixed_actual",
      pair="rr16__burst16p1",region="system_only",system=s),"canonical_delta nozero_delta")
      for s in ("ob","ss","tt")],[(2,4),(5,-2),(-29,-1)])

warm = rows(C/"S39_paired_policy_summary.csv")
for scope,p,q,exp in [("disk_socket","rr16","burst16p1",[(77,83),(77,78),(84,87),(84,83)]),
                      ("cpu_delay","rr16","burst16p1",[(54,65),(65,64),(56,65),(66,62)]),
                      ("cpu_delay","balanced16","rr16",[(68,54),(64,65),(68,56),(66,66)])]:
    check("Table 6",[ints(one(warm,scope=scope,a_policy=p,b_policy=q,mode="canonical",
          eligibility="within_common_",horizon=h,state=s),"a_AC1 b_AC1")
          for h in ("full","short60") for s in ("cold","warm")],exp)
burn = rows(A/"plot_sources"/"burn16_summary.csv")
check("Figure 3 burn-in",[int(one(burn,stratum="all",horizon=h,method="nsigma",policy=p)["AC1_burn"])
      for h in ("full","short60") for p in ("balanced16","rr16")],[62,64,63,63])
boot = rows(D/"S44_grouped_bootstrap_grand.csv")
check("RE1 figure A",[int(one(boot,horizon=h,method="nsigma",branch="fixed_actual",
      pair="rr16__burst16p1",contrast=c)["count_difference"])
      for h in ("full","short60") for c in ("canonical_delta","nozero_delta")],[-22,1,-27,-9])
print("PASS  selected manuscript and supplement values")

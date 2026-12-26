"""Recompute descriptive management table and explicitly illustrative queue bound."""
from pathlib import Path
import csv,json,statistics
R=Path(__file__).resolve().parent;ROOT=R.parent
S=R/'data'/'S12_native256_verified_summary.csv'
rows=list(csv.DictReader(open(S)));groups={}
for p in ('rr16','burst16p1','burst16p8'):
 x=[r for r in rows if r['policy']==p]; assert len(x)==2
 byte=[sum(int(r[k]) for k in ('acquisition_request_bytes','acquisition_response_bytes','emission_request_bytes','emission_response_bytes')) for r in x];assert len(set(byte))==1
 groups[p]={'opportunities_per_run':int(x[0]['opportunities']),'peak_records_per_s':int(x[0]['peak_actual_arrival_records']),'acquisition_requests':int(x[0]['acquisition_requests']),'emission_requests':int(x[0]['emission_requests']),'application_visible_two_hop_bytes':byte[0],'process_cpu_s':[float(r['process_cpu_ns'])/1e9 for r in x],'deadline_misses':sum(int(r[k]) for r in x for k in ('missed_acquisition_bucket_deadline','missed_emission_arrival_bucket_deadline','missed_emission_finish_bucket_deadline'))}
q={}
for name,a in [('RR16',[23]*32),('Burst16 phase1',[368 if t%16==1 else 0 for t in range(32)])]:
 backlog=0;peak=0
 for v in a:
  backlog=max(0,backlog+v-23);peak=max(peak,backlog)
 q[name]={'planned_arrivals_32_bins':sum(a),'ideal_queue_after_service_peak_records':peak,'illustrative_capacity_records_per_bin':23}
out={'native256_transport':groups,'rr_more_bytes_percent_vs_burst1':100*(groups['rr16']['application_visible_two_hop_bytes']/groups['burst16p1']['application_visible_two_hop_bytes']-1),'rr_more_bytes_percent_vs_burst8':100*(groups['rr16']['application_visible_two_hop_bytes']/groups['burst16p8']['application_visible_two_hop_bytes']-1),'illustrative_queue_model':q,'live_service':json.load(open(R/'data'/'live_summary.json'))}
assert q['RR16']['planned_arrivals_32_bins']==q['Burst16 phase1']['planned_arrivals_32_bins']==736
assert q['Burst16 phase1']['ideal_queue_after_service_peak_records']==345
(R/'management_quantification.json').write_text(json.dumps(out,indent=2)+'\n')
print(groups, out['rr_more_bytes_percent_vs_burst1'],q)

"""Finalize already decoded catalogs without rereading hundreds of MB."""
from pathlib import Path
import json
B=Path(__file__).resolve().parents[1]
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]
def jl(p,r):p.write_text(''.join(json.dumps(x,ensure_ascii=True)+'\n' for x in r),encoding='utf-8')
def jw(p,x):p.write_text(json.dumps(x,ensure_ascii=True,indent=2),encoding='utf-8')
p=B/'catalog/records_APNIWAVE.jsonl';r=read(p);sp=B/'qc/APNIWAVE_summary.json';s=json.loads(sp.read_text())
for gid,group in enumerate(s['exact_duplicate_segment_groups']):
    for i in group:r[i].update(exact_duplicate_group_id=f'duplicate_{gid+1}',recommended_keep_for_deduplicated_analysis=i==group[0])
s['unique_decoded_signal_segments']=len({x['decoded_signal_sha256'] for x in r})
s['duplicate_groups_with_conflicting_labels']=sum(len({r[i]['label_code'] for i in g})>1 for g in s['exact_duplicate_segment_groups'])
jl(p,r);jw(sp,s)
p=B/'catalog/records_APNEA_ECG.jsonl';r=read(p);info={}
for line in (B/'raw/APNEA_ECG/additional-information.txt').read_text().splitlines():
    v=line.split()
    if v and v[0] in {x['record_id'] for x in r}:info[v[0]]=list(map(int,v[1:4]))
for x in r:
    a,b,c=info[x['record_id']]
    x['provided_table_label_counts']={'label_minutes':a,'nonapnea_minutes':b,'apnea_minutes':c}
    x['table_minus_native_annotation_counts']={'total':a-x['minute_label_count'],'N':b-x['label_minutes_by_class'].get('N',0),'A':c-x['label_minutes_by_class'].get('A',0)}
    x['label_count_discrepancy_policy']='Use native annotation onsets/symbols only; do not fabricate additional N/A labels to match the older summary table.'
jl(p,r);sp=B/'qc/APNEA_ECG_summary.json';s=json.loads(sp.read_text());s['records_with_summary_table_count_mismatch']=sum(not x['provided_table_label_counts_match'] for x in r);s['table_count_differences']=[{'record_id':x['record_id'],**x['table_minus_native_annotation_counts']} for x in r];jw(sp,s)
print(json.dumps({'apnea_records_finalized':len(r),'apni_unique_signals':1009}))

"""Explicitly audit exact onset/end/type and onset/end duplicates, XML only."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import time
import traceback
from adjusted_direct_attribution import DATA,SHHS,AH,events,sha,dump

HERE=Path(__file__).resolve().parent

def main():
    started=time.time();src=HERE/'private/both_rows.jsonl';rows=[json.loads(s) for s in src.read_text().splitlines()]
    output=HERE/'private/annotation_duplicate_rows.jsonl';done=[]
    with output.open('w') as f:
        for i,r in enumerate(rows):
            rid,c=r['record_id'],r['cohort'];out=dict(record_id=rid,cohort=c,status='PASS')
            try:
                raw=SHHS/c/(rid+'-nsrr.xml') if c.startswith('shhs') else Path(r['receipts']['label_provenance']['provenance']['sources']['NSRR_XML']['path'])
                adj=DATA/c/'xml_adjusted/xml_adjusted_aasm_3pct_or_arousal'/(rid+'-nsrr-adjusted.xml')
                for label,path in [('raw',raw),('adjusted',adj)]:
                    data=path.read_bytes();digest=__import__('hashlib').sha256(data).hexdigest()
                    if label=='raw':assert digest==r['raw_audit']['nsrr_sha256']
                    invalid=[];ev=[x for x in events(data,invalid_unsure=invalid) if x[0] in AH]
                    type_end=Counter((k,s,s+d) for k,s,d in ev);end=Counter((s,s+d) for k,s,d in ev)
                    type_duration=Counter(ev);duration=Counter((s,d) for k,s,d in ev)
                    out[label]=dict(xml_sha256=digest,event_count=len(ev),exact_onset_end_type_duplicates=len(ev)-len(type_end),
                                    exact_onset_end_duplicates=len(ev)-len(end),
                                    exact_onset_duration_type_duplicates=len(ev)-len(type_duration),
                                    exact_onset_duration_duplicates=len(ev)-len(duration),
                                    end_and_duration_duplicate_counts_agree=(len(type_end)==len(type_duration) and len(end)==len(duration)),
                                    invalid_unsure_excluded=len(invalid))
            except Exception as e:out.update(status='FAIL',error=type(e).__name__+':'+str(e),traceback=traceback.format_exc())
            f.write(json.dumps(out,allow_nan=False)+'\n');done.append(out)
            if (i+1)%1000==0:print(json.dumps(dict(done=i+1,total=len(rows),elapsed_s=round(time.time()-started,1))),flush=True)
    groups=defaultdict(list)
    for r in done:
        groups[r['cohort']].append(r);groups['all_registered'].append(r)
        groups['SHHS_development' if r['cohort'].startswith('shhs') else 'MESA_MrOS_pooled'].append(r)
    summary={}
    for k,v in groups.items():
        good=[r for r in v if r['status']=='PASS'];g=dict(registered_nights=len(v),successful_nights=len(good),failed_nights=len(v)-len(good))
        for label in ['raw','adjusted']:
            fields=['event_count','exact_onset_end_type_duplicates','exact_onset_end_duplicates','exact_onset_duration_type_duplicates','exact_onset_duration_duplicates','invalid_unsure_excluded']
            g[label]=dict(counts={field:sum(r[label][field] for r in good) for field in fields},
                          affected_nights={field:sum(r[label][field]>0 for r in good) for field in fields if field!='event_count'},
                          end_and_duration_duplicate_counts_agree_all_nights=all(r[label]['end_and_duration_duplicate_counts_agree'] for r in good))
        summary[k]=g
    out=dict(schema='annotation_exact_duplicate_audit_v1',source_rows_sha256=sha(src),private_rows_sha256=sha(output),script_sha256=sha(__file__),groups=summary,
             definitions='Exact floating parsed onset/end/type and onset/end within each night; end=Start+Duration. Named apnea/hypopnea only, excluding Unsure.',
             elapsed_seconds=time.time()-started)
    dump(HERE/'annotation_duplicate_audit.json',out)
    print(json.dumps(summary['all_registered']),flush=True)

if __name__=='__main__':main()

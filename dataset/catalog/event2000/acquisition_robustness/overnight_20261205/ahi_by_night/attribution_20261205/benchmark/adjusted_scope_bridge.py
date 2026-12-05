"""Bridge existing adjusted XML to frozen HDF window labels on identical clocks.

This reads XML and cached probabilities only; HDF/waveform arrays are not read.
Every recreated respiratory and sleep target array must match the previous
frozen label hash before the night enters the matched-scope diagnostics.
"""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
import hashlib
import io
import json
from pathlib import Path
import sys
import time
import traceback
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'window_oracle'))
sys.path.insert(0,'/path/to/project/Baseline/baseline_reproduction/reviews/20261128_manual_sleep_eval_v2')
from manual_labels import _functions
from window_attribution import load_frozen_release,source_targets,analyze_arrays,summarize
from adjusted_direct_attribution import DATA,AH,SHHS,events,sha,dump

def arraysha(a,dtype):return hashlib.sha256(np.ascontiguousarray(a,dtype=dtype).tobytes()).hexdigest()

def check(row,direct,decode,target_fn):
    rid,c=row['record_id'],row['cohort'];prov=row['receipts']['label_provenance'];duration=row['duration_seconds']
    pred=row['receipts']['predictions'];pb=Path(pred['path']).read_bytes();assert hashlib.sha256(pb).hexdigest()==pred['sha256']
    with np.load(io.BytesIO(pb),allow_pickle=False) as z:
        intervals=z['intervals'].astype(np.int64);rp=z['respiratory_probability'];sp=z['sleep_probability']
    assert arraysha(intervals,np.int64)==prov['intervals_sha256']
    if c.startswith('shhs'):
        rawpath=SHHS/c/(rid+'-nsrr.xml')
        profpath=SHHS.parent/'annotations-events-profusion'/c/(rid+'-profusion.xml')
    else:
        rawpath=Path(prov['provenance']['sources']['NSRR_XML']['path'])
        profpath=Path(prov['provenance']['sources']['Profusion_XML']['path'])
    nb=rawpath.read_bytes();fb=profpath.read_bytes()
    assert hashlib.sha256(nb).hexdigest()==row['raw_audit']['nsrr_sha256']
    assert hashlib.sha256(fb).hexdigest()==row['raw_audit']['profusion_sha256']
    timeline=np.asarray(_functions()['sleep'](nb,fb,duration)['timeline'])
    full=int((timeline==1).sum());assert full==row['raw_audit']['full_manual_sleep_seconds']
    samples=timeline[intervals[:,0,None]+np.arange(10)]
    ms=(samples==1).sum(axis=1);ks=(samples>=0).sum(axis=1)
    ys=np.where(ks==10,(ms>=5).astype(int),-1).astype(np.int8)
    assert arraysha(ys,np.int8)==prov['manual_sleep_labels_sha256'],'MANUAL_SLEEP_TARGET_HASH_MISMATCH'
    adjusted=DATA/c/'xml_adjusted/xml_adjusted_aasm_3pct_or_arousal'/(rid+'-nsrr-adjusted.xml')
    ab=adjusted.read_bytes();assert hashlib.sha256(ab).hexdigest()==direct['adjusted_xml_sha256']
    ev=np.array(sorted((s,s+d) for k,s,d in events(ab) if k in AH),float).reshape(-1,2)
    starts=intervals[:,0]-40
    yr=source_targets(ev[:,0],ev[:,1],duration,starts,target_fn).astype(np.int8)
    # No unknown-label mask is guessed. A mismatch is a retained failed night.
    assert arraysha(yr,np.int8)==prov['respiratory_labels_sha256'],'ADJUSTED_RESPIRATORY_TARGET_HASH_MISMATCH'
    res=analyze_arrays(starts,rp,sp,ms,ks,ev[:,0],ev[:,1],duration,full,yr,decode=decode,target_fn=target_fn,
                       reference_ahi=row['official_reference']['ahi'] if row['official_reference']['available'] else None)
    assert res['counts']['source_window_clusters']==row['counts']['hdf_window_oracle']
    assert res['ahi']['source_window_clusters']==row['hdf_window_oracle']
    assert res['ahi']['automatic']==row['original_auto']
    return dict(record_id=rid,canonical_person_id=row['canonical_person_id'],cohort=c,status='PASS',
                official_reference=row['official_reference'],analysis=res,
                target_hashes_verified=dict(respiratory=prov['respiratory_labels_sha256'],sleep=prov['manual_sleep_labels_sha256']),
                source_hashes=dict(prediction=pred['sha256'],adjusted_xml=direct['adjusted_xml_sha256']))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--cohort',default='mesa');ap.add_argument('--limit',type=int,default=0);args=ap.parse_args()
    start=time.time();decode,target_fn,identity=load_frozen_release()
    src=HERE/'private/both_rows.jsonl';rows=[json.loads(s) for s in src.read_text().splitlines()]
    rows=[r for r in rows if args.cohort=='all' or r['cohort']==args.cohort]
    if args.limit:rows=rows[:args.limit]
    directpath=HERE/'private'/('adjusted_direct_'+args.cohort+'.jsonl')
    direct={r['record_id']:r for s in directpath.read_text().splitlines() if (r:=json.loads(s))}
    tag=args.cohort+('_pilot' if args.limit else '');outpath=HERE/'private'/('adjusted_scope_'+tag+'.jsonl')
    allout=[]
    with outpath.open('w') as f:
        for i,row in enumerate(rows):
            try:r=check(row,direct[row['record_id']],decode,target_fn)
            except Exception as e:r=dict(record_id=row['record_id'],canonical_person_id=row['canonical_person_id'],cohort=row['cohort'],status='FAIL',official_reference=row['official_reference'],error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc())
            f.write(json.dumps(r,allow_nan=False)+'\n');allout.append(r)
            if args.limit or (i+1)%200==0:print(json.dumps(dict(done=i+1,total=len(rows),failed=sum(r['status']!='PASS' for r in allout),elapsed_s=round(time.time()-start,1))),flush=True)
    groups=defaultdict(list)
    for r in allout:groups[r['cohort']].append(r)
    out=dict(schema='adjusted_xml_matched_scope_bridge_v1',source_rows_sha256=sha(src),source_direct_rows_sha256=sha(directpath),script_sha256=sha(__file__),
             shared_code_sha256=sha(HERE.parent/'window_oracle/window_attribution.py'),private_rows_sha256=sha(outpath),frozen_identity=identity,
             elapsed_seconds=time.time()-start,pilot_limit=args.limit,groups={})
    for k,v in groups.items():
        good=[r for r in v if r['status']=='PASS' and r['official_reference']['available']]
        diag=summarize(r['analysis'] for r in good)
        diag.update(registered_nights=len(v),successful_nights=sum(r['status']=='PASS' for r in v),official_reference_nights=sum(r['official_reference']['available'] for r in v),
                    failed_nights=sum(r['status']!='PASS' for r in v),failures=dict(Counter(r.get('error') for r in v if r['status']!='PASS')),
                    all_successful_resp_and_sleep_target_hashes_match=True,all_successful_hdf_decoded_counts_match=True)
        out['groups'][k]=diag
    out['limitations']=['Only successful, hash-matched nights enter matched-scope diagnostic denominators; all failures remain separately counted.',
                       'Adjusted XML is a historical project-derived event set; historical generator hash and clinically harmonized qualification are not established.',
                       'Manual source readouts are diagnostic interventions, not an achievable model upper bound.']
    dump(HERE/('adjusted_scope_bridge_'+tag+'.json'),out)
    print(json.dumps(dict(output='adjusted_scope_bridge_'+tag+'.json',groups={k:dict(nights=v['nights'],failed=v['failed_nights'],readouts=v.get('readouts')) for k,v in out['groups'].items()})),flush=True)

if __name__=='__main__':main()

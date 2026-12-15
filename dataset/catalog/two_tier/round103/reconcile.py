"""Summarise complete, signed-off historical template batches by public source.

This checks receipt coverage. Only the private host can reproduce batch
validation against individual result files and the pinned reference caches.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY = '190d41860106edb3d3a08a2908b60add218d5b148664810a6ca296280f49e476'
RECEIPTS = '5a3e0e10edcfd638d0e89b125ede58eec2cd16fb0a4f3c8a796be26728838a9f'


def verified(path, h):
    buf=path.read_bytes().replace(b'\r\n',b'\n')
    if sha256(buf).hexdigest()!=h:
        raise ValueError("Unexpected file contents")
    return buf


def reconcile(registry):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    candidates = sorted(map(json.loads,verified(registry,REGISTRY).splitlines()), key=lambda x:x['record_key'])
    old = list(map(json.loads,(HERE.parent/'round058/records.jsonl').read_bytes().splitlines()))
    assert len(candidates)==len(old)==len({r['record_key'] for r in candidates})==1108
    for i,(x,y) in enumerate(zip(candidates,old)):
        assert y['query_ordinal']==i and all(x[k]==y[k] for k in ('record_key','dataset_id'))
    receipts=json.loads(verified(HERE/'receipts.json',RECEIPTS))
    result={}
    for scope,n in [('shhs_main',8080),('shhs_extra',541),('mesa_mros',5542)]:
        receipt=receipts[scope]
        previous=json.loads((HERE.parent/'round058/receipts'/(scope+'.json')).read_bytes())
        assert receipt['run_id']==previous['run_id']
        assert all(b in receipt['batches'] for b in previous['batches'])
        assert receipt['exact_existing_cache_fingerprint_pairs']==0
        assert receipt['completed_batches_verified']==receipt['planned_batches']==len(receipt['batches'])==18
        done, added = Counter(), Counter()
        seen=set()
        pairs=0
        for batch in receipt['batches']:
            j=batch['batch']
            assert j not in seen and 0<=j<18
            seen.add(j)
            selected=old[j*64:(j+1)*64]
            assert batch['query_records']==len(selected)
            assert batch['complete_result_records']==n
            assert batch['candidate_peak_entries']==batch['strong_candidate_peak_entries']==0
            assert batch['query_reference_pairs']==n*len(selected)
            pairs+=n*len(selected)
            for record in selected:
                prior=record['template_batch_by_scope'][scope]
                assert prior in (None,j)
                done[record['dataset_id']]+=1
                if prior is None:
                    added[record['dataset_id']]+=1
        assert sum(done.values())==1108 and pairs==receipt['covered_record_pairs']==n*1108
        result[scope]=dict(references=n,query_records=1108,covered_pairs=pairs,by_source=done,
                           newly_documented=sum(added.values()),newly_documented_by_source=added,
                           exact_matches=0,review_peaks=0)
    return dict(registry_sha256=REGISTRY,scopes=result,unique_queries=1108,
                historical_template_pairs=sum(t['covered_pairs'] for t in result.values()),
                current_fit_flow_overrides_in_historical_templates=False,strict_added=0)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--registry",type=Path,default=HERE.parents[2]/'experiment_ready/training_ready_v2/registry.jsonl')
    print(json.dumps(reconcile(ap.parse_args().registry),indent=2))

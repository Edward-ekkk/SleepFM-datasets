"""Recount MGH outcomes from private night records and replay two frozen predictions."""
import json
from pathlib import Path

import numpy as np
from frozen_night import FrozenNight
from mgh_nights import BASE


def grade(x):return sum(x>=t for t in [5,15,30])


def main():
    root=Path(__file__).resolve().parent/'mgh';ds=BASE/'staging/dataset';site=json.loads((root/'mgh_aggregate.json').read_bytes())
    nights={r['rid']:r for r in map(json.loads,(root/'mgh_records.private.jsonl').read_bytes().splitlines())}
    registry={r['record_id']:r for b in (ds/'experiment_ready').glob('event2000_physionet_b*') for r in map(json.loads,(b/'inference_registry.jsonl').read_bytes().splitlines())}
    assert set(nights)==set(registry) and len(nights)==993
    truth_events=0; matrix=np.zeros((4,4),dtype=int);failed=0
    for r in nights.values():
        g=r['ref'];pred=r['pred']
        if g is None:continue
        truth_events+=g['events']; label=grade(g['events']/g['tst_hours']);assert label==g['grade']
        if pred['status']=='SUCCESS':
            val=3600*pred['predicted_event_count']/pred['predicted_sleep_seconds'];out=grade(val)
            assert val==pred['predicted_ahi'] and out==pred['original_grade'];matrix[label,out]+=1
        else:failed+=1
    assert matrix.tolist()==site['groups']['all']['cm'] and int(matrix.trace())==site['groups']['all']['correct']
    gate=json.loads((BASE/'round276_external_eval/public_gate.json').read_bytes()); released=0
    for r in gate['records']:
        if not(r['record_key'].startswith('PHYSIONET_2018:') and r['release_for_frozen_inference']):continue
        rid=r['record_key'].split(':',1)[1];assert registry[rid]['signal_sha256']==r['source_signal_sha256']
        assert r['fitted_nights_screened']==6173 and r['related_unfitted_visits_checked']==122;released+=1
    assert released==site['groups']['existing_full_training_overlap_gate']['in_scope']
    replay=FrozenNight();ids=sorted(registry)
    fields=['predicted_event_count','predicted_sleep_seconds','original_grade','predicted_ahi','observed_seconds']
    for rid in (ids[0],ids[-1]):
        r=registry[rid]
        with np.load(ds/r['signal_path'],allow_pickle=False) as z,np.load(ds/r['plan_path'],allow_pickle=False) as plan:
            x=z['x'];p=replay.score(x,plan['input_starts_seconds'],x.shape[1]//32)
        assert all(p[k]==nights[rid]['pred'][k] for k in fields)
    receipt=dict(nights_recounted=len(nights),realized_correct=int(matrix.trace()),manual_apnea_hypopnea_events=truth_events,
                 reference_known_prediction_failures=failed,full_overlap_receipts_rechecked=released,
                 fresh_gpu_replay_nights=2,fields_equal=fields)
    (root/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))


if __name__=='__main__':main()

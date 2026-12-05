"""Replay frozen 993-night MGH outputs and align source stages/events on the exact grid.

Private per-night arrays stay on the compute server. All centers are selected by
four-channel signal QC only. Sleep labels are read from the original 200-Hz
MATLAB stage masks previously checked against all samples in the source export.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

BASE = Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')
OLD = BASE/'ahi_external_20261205'
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(OLD))
from frozen_night import FrozenNight, verify
from mgh_nights import POS


def registries():
    ds = BASE/'staging/dataset'
    for batch in sorted((ds/'experiment_ready').glob('event2000_physionet_b*')):
        source = 'physionet2018_unknown_v2' if batch.name.endswith('010') else 'physionet2018_v1'
        audits = {i['record_id']:i for i in map(json.loads, (batch/'native_source_validation.jsonl').read_bytes().splitlines())}
        for row in map(json.loads, (batch/'inference_registry.jsonl').read_bytes().splitlines()):
            rid = row['record_id']
            yield (row, audits[rid], ds/row['signal_path'], ds/row['plan_path'],
                   batch/'source_intervals/PHYSIONET_2018'/f'{rid}.jsonl',
                   ds/'candidates'/source/'native_audit'/f'{rid}_native_label_masks.npz')


def stage_centers(stage,starts):
    # Each 10s center lies on the integer 10s grid. The last partial 10s
    # epoch cannot be a valid center under the original 900s trimming rule.
    bins = stage[:len(stage)//2000*2000].reshape(-1,2000)
    ix = (starts+40)//10
    assert np.array_equal(ix*10,starts+40)
    sleep = np.count_nonzero(bins>0, axis=1)[ix] / 200.
    known = np.count_nonzero(bins>=0, axis=1)[ix] / 200.
    return sleep,known


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--limit', type=int, default=993)
    a=p.parse_args()
    folder=HERE/'private';folder.mkdir(exist_ok=True,parents=True)
    old={row['rid']:row for row in map(json.loads,(OLD/'mgh/mgh_records.private.jsonl').read_bytes().splitlines())}
    regs=list(registries());assert len(old)==len(regs)==993 and set(old)=={r[0]['record_id'] for r in regs}
    assert len({r[0]['source_file_sha256']['.mat'] for r in regs})==993
    sys.path.insert(0,str(BASE/'staging/dataset/experiment_ready'))
    from common import strict_starts
    model=FrozenNight();original_point=model.point_prediction
    def capture(intervals, event, sleep, duration, threshold):
        return original_point(intervals,event,sleep,duration,threshold), event, sleep
    model.point_prediction=capture
    binding=hashlib.sha256(Path(__file__).read_bytes()+(OLD/'frozen_night.py').read_bytes()).hexdigest()
    for i,(rec,audit,sig,plan,event_file,stages) in enumerate(regs[:a.limit],1):
        rid=rec['record_id'];target=folder/(rid+'.npz');prior=old[rid]
        if target.exists():
            with np.load(target,allow_pickle=False) as z:assert str(z['binding'])==binding
            continue
        verify(sig,rec['signal_sha256']);verify(plan,rec['plan_sha256']);verify(event_file,rec['source_intervals_sha256'])
        assert rec['source_file_sha256']==audit['source_file_sha256'] and audit['corrected_MAT_sleep_equals_all_original_samples']
        with np.load(sig,allow_pickle=False) as z: x=z['x'];starts,_=strict_starts(z['signal_valid_1s'],x)
        with np.load(plan,allow_pickle=False) as z:assert np.array_equal(starts,z['input_starts_seconds'])
        duration=x.shape[1]//32
        with np.load(stages,allow_pickle=False) as z:stage=z['mat_stage']
        assert stage.ndim==1 and len(stage)==round(audit['duration_seconds']*200) and np.isin(stage,[-1,0,1,2,3,4]).all()
        sleep, known=stage_centers(stage,starts); full_sleep=np.count_nonzero(stage>0)/200
        assert abs(prior['ref']['tst_hours']*3600-full_sleep)<1e-6 and duration<=len(stage)/200<duration+1
        events=[json.loads(line) for line in event_file.read_bytes().splitlines() if line.strip()]
        assert Counter(e['native_type'] for e in events)==Counter(audit['event_counts'])
        ev=sorted((e['onset_sample200'],e['end_sample200']) for e in events if e['native_type'] in POS)
        assert len(set(ev))==len(ev)==prior['ref']['events']==audit['positive_events']
        pairs=np.asarray(ev,dtype=np.int64).reshape(-1,2)
        assert np.all((pairs[:,1]>pairs[:,0])&(pairs[:,0]>=0)&(pairs[:,1]<=len(stage)))
        result,rprob,sprob=model.score(x,starts,duration)
        for k in ('predicted_ahi','original_grade','predicted_event_count','predicted_sleep_seconds','observed_seconds','status'):
            assert result[k]==prior['pred'][k],(i,k,result[k],prior['pred'][k])
        temp=target.with_suffix('.tmp.npz')
        np.savez_compressed(temp,starts=starts,known=known,sleep=sleep,duration=duration,full_sleep=full_sleep,
                            onsets=pairs[:,0]/200., ends=pairs[:,1]/200., onset_stages=stage[pairs[:,0]],
                            rprob=rprob,sprob=sprob,binding=binding,stage_sha256=hashlib.sha256(stages.read_bytes()).hexdigest())
        temp.replace(target)
        if i%50==0 or i==a.limit:print('verified and scored',i,flush=True)


if __name__=='__main__':main()

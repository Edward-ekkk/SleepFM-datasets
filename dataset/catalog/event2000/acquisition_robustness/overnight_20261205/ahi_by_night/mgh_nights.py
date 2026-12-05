"""Score each registered MGH Challenge 2018 record with its original AIRFLOW input.

No official clinical AHI is used. The source-defined endpoint counts explicitly
scored apnea/hypopnea events per annotated sleep hour across the recording
(treatment may be present). Also report a sensitivity analysis retaining grades
stable to stricter event inclusion and unresolved partial obstruction labels.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from frozen_night import FrozenNight, verify

POS = {'resp_centralapnea','resp_obstructiveapnea','resp_mixedapnea','resp_hypopnea'}
BASE = Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')


def reference(audit, intervals, stage_path):
    with np.load(stage_path, allow_pickle=False) as ann:
        stage = ann['mat_stage']
        native = ann['wfdb_stage']
    assert stage.ndim == 1 and len(stage)==round(audit['duration_seconds']*200) and native.shape==stage.shape
    assert np.isin(stage, [-1,0,1,2,3,4]).all() and audit['corrected_MAT_sleep_equals_all_original_samples']
    assert audit['source_file_sha256']['-arousal.mat'] and audit['corrected_annotation_member_sha256']
    sleep_h = np.count_nonzero(stage>0)/200/3600
    if sleep_h <= 0:
        return None
    events = [json.loads(line) for line in intervals.read_bytes().splitlines() if line.strip()]
    assert Counter(e['native_type'] for e in events)==Counter(audit['event_counts'])
    positive = [e for e in events if e['native_type'] in POS]
    assert len(positive)==audit['positive_events'] and len({(e['native_type'],e['onset_sample200'],e['end_sample200']) for e in positive})==len(positive)
    assert all(0<=e['onset_sample200']<e['end_sample200']<=len(stage) for e in positive)
    restrictive = sum(e['end_sample200']-e['onset_sample200']>=2000 and stage[e['onset_sample200']]>0 and native[e['onset_sample200']]>0 for e in positive)
    partial = sum(e['native_type'].startswith('resp_') and e['native_type'] not in POS for e in events)
    from timebase_window_current_v1.inference import severity
    ahi = len(positive)/sleep_h
    return dict(grade=severity(ahi), ahi=ahi, tst_hours=sleep_h, events=len(positive),
                stable=severity(restrictive/sleep_h)==severity((len(positive)+partial)/sleep_h))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--device',default='cuda:0')
    args=p.parse_args(); args.output.mkdir(parents=True,exist_ok=True)
    ds=BASE/'staging/dataset'; exp=ds/'experiment_ready'
    sys.path.insert(0,str(exp));from common import strict_starts
    model=FrozenNight(device=args.device)
    from timebase_window_current_v1.inference import severity
    gate=json.loads((BASE/'round276_external_eval/public_gate.json').read_bytes())
    released={i['record_key'] for i in gate['records'] if i['release_for_frozen_inference']}
    fingerprints=set(); rows=[]
    private=args.output/'mgh_records.private.jsonl'
    previous={r['rid']:r for r in map(json.loads,private.read_bytes().splitlines())} if private.exists() else {}
    for batch in sorted(exp.glob('event2000_physionet_b*')):
        native_dir='physionet2018_unknown_v2' if batch.name.endswith('010') else 'physionet2018_v1'
        audits={i['record_id']:i for i in map(json.loads,(batch/'native_source_validation.jsonl').read_bytes().splitlines())}
        for r in map(json.loads,(batch/'inference_registry.jsonl').read_bytes().splitlines()):
            rid=r['record_id'];assert r['source_file_sha256']['.mat'] not in fingerprints;fingerprints.add(r['source_file_sha256']['.mat'])
            if rid in previous:
                rows.append(previous[rid]); continue
            sig=ds/r['signal_path'];plan=ds/r['plan_path'];ev=batch/'source_intervals/PHYSIONET_2018'/f'{rid}.jsonl'
            verify(sig,r['signal_sha256']);verify(plan,r['plan_sha256']);verify(ev,r['source_intervals_sha256'])
            audit=audits[rid]; assert r['source_file_sha256']==audit['source_file_sha256']
            gt=reference(audit,ev,ds/'candidates'/native_dir/'native_audit'/f'{rid}_native_label_masks.npz')
            with np.load(sig,allow_pickle=False) as signal, np.load(plan,allow_pickle=False) as windows:
                x=signal['x']; starts,_=strict_starts(signal['signal_valid_1s'],x)
                assert np.array_equal(starts,windows['input_starts_seconds'])
            pred=model.score(x,starts,x.shape[1]//32)
            row=dict(rid=rid, ref=gt, pred=pred, training_overlap_screen_released='PHYSIONET_2018:'+rid in released)
            with private.open('a') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
            rows.append(row)
            if len(rows)%50==0:print('finished',len(rows),flush=True)
    assert len(fingerprints)==len(rows)==len({r['rid'] for r in rows})==993
    output={'source_originals':994,'registered_signal_nights':993,'excluded_no_registered_four_channel_input':1,
            'reference':'Scorer-tagged apnea/hypopnea count / all staged sleep hours across recording; no published individual diagnostic AHI. May include treated sleep.',
            'primary_source_url':'https://physionet.org/content/challenge-2018/1.0.0/', 'groups':{}}
    for group, population in [('all',rows),('unchanged_grade_under_event_sensitivity',[r for r in rows if r['ref'] and r['ref']['stable']]),('existing_full_training_overlap_gate',[r for r in rows if r['training_overlap_screen_released']])]:
        scored=[r for r in population if r['ref'] and r['pred']['status']=='SUCCESS']
        cm=np.zeros((4,4),int)
        for r in scored:cm[r['ref']['grade'],r['pred']['original_grade']]+=1
        output['groups'][group]={'in_scope':len(population),'reference':sum(r['ref'] is not None for r in population),'scored':len(scored),'correct':int(np.trace(cm)),
                                 'accuracy':float(np.trace(cm)/len(scored)) if scored else None,'cm':cm.tolist(),
                                 'coverage_median':float(np.median([r['pred']['coverage_fraction'] for r in scored])) if scored else None}
    (args.output/'mgh_aggregate.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output),flush=True)


if __name__=='__main__':main()

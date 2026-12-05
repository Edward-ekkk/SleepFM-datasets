"""Re-evaluate frozen baseline readouts on existing probabilities, without GPU.

The historical HDF window labels and raw NSRR A/H annotations are separate
references. Their disagreement is measured, never silently reconciled.
Per-night identifiers and event-level results remain in private/.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback
import xml.etree.ElementTree as ET

os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import numpy as np

HERE=Path(__file__).resolve().parent
OLD=Path('/path/to/project/Baseline/baseline_reproduction/reviews/20261128_manual_sleep_eval_v2').resolve()
RELEASE=Path('/path/to/project/sah/timebase/runs/timebase_window_current_20261115/versions/7ccce9bf08a499c2')
SHARED=HERE.parent/'window_oracle'
sys.path.insert(0,str(OLD))
sys.path.insert(0,str(SHARED))
from evaluate import FrozenInputs, load_controller, load_plan
from manual_labels import load_labels, _functions
from window_attribution import load_frozen_release, source_targets, analyze_arrays

def read(path): return json.loads(Path(path).read_bytes())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path, obj):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    tmp=Path(str(path)+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    tmp.replace(path)
def grade(x): return None if x is None else int(np.searchsorted([5.,15.,30.],x,side='right'))

def identity_check():
    manifest=read(RELEASE/'data/MANIFEST.json')
    groups=defaultdict(list)
    for r in manifest['rows']:groups[r['usage_role']].append(r)
    people={k:{r['canonical_person_id'] for r in v} for k,v in groups.items()}
    roles={k:dict(records=len(v),ready_records=sum(r.get('status')=='READY' for r in v),people=len(people[k])) for k,v in groups.items()}
    current=Path(read(RELEASE/'data/SOURCE_BINDING.json')['current_path'])
    result=read(RELEASE/'evaluation/RESULT.json')
    out=dict(schema='baseline_identity_audit_v1',roles=roles,
             train_val_select_person_overlap=len(people['train']&people['val_select']),
             val_cal_val_select_person_overlap=len(people['val_cal']&people['val_select']),
             external_any_fitting_person_overlap=len(people['external']&(people['train']|people['val_cal']|people['val_select'])),
             shhs_reported_role=result['identity']['role'],shhs_reported_scope=result['scope'],
             shhs_development_result=result['metrics'],shhs_development_people=result['people'],
             current_independent_test_certified=read(current)['independent_test_certified'],
             independent_shhs_test_accuracy=None,
             independent_test_status='No certified independent SHHS test identified in the frozen release, deployed external manifest or existing manual-sleep results. VAL_SELECT is checkpoint-selection development data.',
             protected_outcomes_opened_by_this_audit=False,
             provenance={str(p):sha(p) for p in [RELEASE/'data/MANIFEST.json',RELEASE/'data/SOURCE_BINDING.json',RELEASE/'evaluation/RESULT.json',RELEASE/'METHOD_CONTRACT.json',current]})
    out['shhs_development_result'].pop('failure_record_ids',None)
    out['shhs_development_result'].pop('unknown_reference_record_ids',None)
    dump(HERE/'identity_audit.json',out)
    print(json.dumps({k:v for k,v in out.items() if k not in ['provenance','shhs_development_result']},ensure_ascii=False),flush=True)

def raw_events(xml):
    events=[]; invalid=[]; categories=Counter(); root=ET.fromstring(xml)
    for node in root.findall('.//ScoredEvent'):
        concept=(node.findtext('EventConcept') or '').split('|')[0].strip().lower()
        if concept not in {'obstructive apnea','central apnea','mixed apnea','hypopnea','apnea'}:continue
        start=float(node.findtext('Start'));end=start+float(node.findtext('Duration'))
        if not np.isfinite(start+end) or start<0 or end<=start:
            invalid.append(dict(concept=concept,start=start,end=end));continue
        events.append((start,end));categories[concept]+=1
    events.sort()
    return np.asarray(events,float).reshape(-1,2),invalid,dict(categories)

def xml_paths(row,label_provenance):
    prov=label_provenance['provenance']
    if row['cohort'].startswith('shhs'):
        base=Path('/path/to/project/data/shhs/polysomnography')
        rid=row['record_id'];visit=row['cohort']
        return (base/'annotations-events-nsrr'/visit/(rid+'-nsrr.xml'),base/'annotations-events-profusion'/visit/(rid+'-profusion.xml'))
    return tuple(Path(prov['sources'][k]['path']) for k in ['NSRR_XML','Profusion_XML'])

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--smoke-per-cohort',type=int,default=0);ap.add_argument('--split',choices=['dev','external','both'],default='both')
    args=ap.parse_args(); identity_check()
    decode,target_fn,decoder_identity=load_frozen_release(RELEASE)
    plan,plan_sha=load_plan(load_controller())
    outdir=HERE/('smoke' if args.smoke_per_cohort else 'private')
    outdir.mkdir(parents=True,exist_ok=True)
    tag=args.split
    output=outdir/(tag+'_rows.jsonl')
    errors=outdir/(tag+'_errors.jsonl')
    done={r['record_id'] for line in output.read_text().splitlines() if (r:=json.loads(line))} if output.exists() else set()
    started=time.time();counts=Counter();source_hashes={}
    for split in (['dev','external'] if args.split=='both' else [args.split]):
        existing=OLD/'results/timebase'/split
        identity=read(existing/'IDENTITY.json')
        source=FrozenInputs(plan,'timebase',split,identity)
        receipt=read(existing/'RESULT.json')
        source_hashes[str(existing/'RESULT.json')]=sha(existing/'RESULT.json')
        source_hashes[str(existing/'IDENTITY.json')]=sha(existing/'IDENTITY.json')
        rows=source.rows
        if args.smoke_per_cohort:
            selected=[];seen=Counter()
            for r in rows:
                if seen[r['cohort']]<args.smoke_per_cohort:selected.append(r);seen[r['cohort']]+=1
            rows=selected
        for index,row in enumerate(rows):
            rid=row['record_id']
            if rid in done:continue
            try:
                src,intervals,_=source.input(row)
                duration=float(src['recording_seconds'])
                arrays,pred_provenance=source.cached(row,intervals,duration)
                oldpath=existing/'records'/(rid+'.json')
                assert sha(oldpath)==receipt['files']['records/'+rid+'.json']
                old=read(oldpath)
                yr,ys,label_provenance=load_labels(src,intervals,split)
                assert label_provenance['respiratory_labels_sha256']==old['label_provenance']['respiratory_labels_sha256']
                assert label_provenance['manual_sleep_labels_sha256']==old['label_provenance']['manual_sleep_labels_sha256']
                with np.load(pred_provenance['path'],allow_pickle=False) as z:sp=z['sleep_probability'].copy()
                rp=arrays['respiratory_probability'];known=ys>=0
                auto=decode(intervals,rp,sp,duration,source.threshold)
                automatic_saved=read(pred_provenance['record_path'])['prediction']
                assert auto['predicted_event_count']==automatic_saved['predicted_event_count']
                assert auto['predicted_sleep_seconds']==automatic_saved['predicted_sleep_seconds']
                manual=decode(intervals[known],rp[known],ys[known].astype(float),duration,source.threshold)
                assert manual['predicted_event_count']==old['point']['predicted_event_count']
                assert manual['predicted_sleep_seconds']==old['point']['predicted_sleep_seconds']
                assert manual['original_grade']==old['point']['original_grade']
                hknown=known&(yr>=0)
                hdf=decode(intervals[hknown],yr[hknown].astype(float),ys[hknown].astype(float),duration,source.threshold)
                auto_known=decode(intervals[known],rp[known],sp[known],duration,source.threshold)
                denom=manual['predicted_sleep_seconds']
                raw_nsrr,raw_prof=xml_paths(row,label_provenance)
                raw_result=None;raw_failure=None;raw_audit={}
                try:
                    nsrr=raw_nsrr.read_bytes();prof=raw_prof.read_bytes()
                    sleep=_functions()['sleep'](nsrr,prof,duration)
                    timeline=np.asarray(sleep['timeline']);full_sleep=int((timeline==1).sum())
                    sec=intervals[:,0,None]+np.arange(10)
                    stage=timeline[sec]
                    manual_s=(stage==1).sum(axis=1);known_s=(stage>=0).sum(axis=1)
                    assert np.array_equal(np.where(known_s==10,(manual_s>=5).astype(int),-1),ys)
                    events,invalid,categories=raw_events(nsrr)
                    raw_audit=dict(nsrr_sha256=hashlib.sha256(nsrr).hexdigest(),profusion_sha256=hashlib.sha256(prof).hexdigest(),
                                   categories=categories,invalid_intervals=len(invalid),source_event_count=len(events),
                                   full_manual_sleep_seconds=full_sleep,exact_manual_sleep_in_observed_seconds=int(manual_s[known].sum()))
                    if invalid:raise ValueError('INVALID_RAW_EVENT_TIMING:'+str(len(invalid)))
                    targets=source_targets(events[:,0],events[:,1],duration,intervals[:,0]-40,target_fn)
                    raw_audit.update(hdf_vs_raw_target_disagreements=int(((yr>=0)&(yr!=targets)).sum()),hdf_known_windows=int((yr>=0).sum()))
                    raw_result=analyze_arrays(intervals[:,0]-40,rp,sp,manual_s,known_s,events[:,0],events[:,1],duration,full_sleep,
                                             targets,decode=decode,target_fn=target_fn,reference_ahi=None)
                except Exception as e:
                    raw_failure=type(e).__name__+': '+str(e)
                out=dict(record_id=rid,canonical_person_id=row['canonical_person_id'],cohort=row['cohort'],split=split,
                         role='development_val_select' if split=='dev' else 'historically_inspected_external',
                         official_reference=old['official_reference'],duration_seconds=duration,
                         original_auto=auto['predicted_ahi'],manual_sleep=manual['predicted_ahi'],
                         denominator_only=auto_known['predicted_event_count']*3600/denom if denom else None,
                         hdf_window_oracle=hdf['predicted_ahi'],
                         counts=dict(auto=auto['predicted_event_count'],manual=manual['predicted_event_count'],hdf_window_oracle=hdf['predicted_event_count']),
                         sleep_seconds=dict(auto=auto['predicted_sleep_seconds'],manual=denom),
                         windows=dict(input=len(yr),manual_known=int(known.sum()),respiratory_known=int((yr>=0).sum())),
                         raw_audit=raw_audit,raw_source_analysis=raw_result,raw_source_failure=raw_failure,
                         receipts=dict(prior_record_sha256=sha(oldpath),predictions=pred_provenance,label_provenance=label_provenance))
                with output.open('a') as f:f.write(json.dumps(out,allow_nan=False)+'\n')
                done.add(rid);counts[row['cohort']]+=1
            except Exception as e:
                with errors.open('a') as f:f.write(json.dumps(dict(record_id=rid,split=split,error=repr(e),traceback=traceback.format_exc()))+'\n')
                print('ERROR',split,index,type(e).__name__,str(e),flush=True)
                if args.smoke_per_cohort:raise
            if (index+1)%100==0 or index+1==len(rows):
                print(json.dumps(dict(split=split,progress=index+1,planned=len(rows),elapsed_s=round(time.time()-started,1),written=len(done))),flush=True)
    run=dict(status='COMPLETE',counts=dict(counts),total_saved=len(done),elapsed_seconds=time.time()-started,
             source_plan_sha256=plan_sha,source_hashes=source_hashes,decoder_identity=decoder_identity,
             script_sha256=sha(__file__),shared_code_sha256=sha(SHARED/'window_attribution.py'),
             primary_reference='unchanged official AHI; role retained',
             raw_reference='all raw NSRR scored apnea/hypopnea intervals, no desaturation/arousal requalification; distinct from official and adjusted HDF labels',
             old_auto_and_manual_replayed=True,new_model_inference=False,protected_outcomes_read=False)
    dump(outdir/(tag+'_RUN.json'),run)
    print(json.dumps(run),flush=True)

if __name__=='__main__':main()

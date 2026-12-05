"""Human-event window readout using cached model night counts for small cohorts.

The earlier small-cohort run retained model night counts, not raw probabilities.
This CPU-only diagnostic rebuilds manual exposure and the source event-list
geometry, verifies the previous model denominator and reference, and compares
the new manual-window readout to that pinned cached model result. No model
event overlap graph can be reconstructed from night totals; it is unavailable.
"""
from collections import Counter, defaultdict
import argparse
import copy
import json
from pathlib import Path
import sys

import numpy as np

from window_attribution import (THRESHOLD, _contains, _visible, grade,
    load_frozen_release, overlap_graph, sha, source_targets, summarize)

HERE=Path(__file__).resolve().parent
OUTPUTS=HERE.parents[1]
DATA=OUTPUTS/'dataset_acquisition_20261129'
DS=DATA/'SleepFM/dataset'
OLD=OUTPUTS/'ahi_manual_20261205/other'
PREV=OUTPUTS/'ahi_external_20261205'
MODEL=OUTPUTS/'overnight_20261205_0420/isleeps/model_local'


def load(path):return json.loads(path.read_bytes())
def rows(path):return [json.loads(line) for line in path.read_bytes().splitlines() if line.strip()]
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')


def exposure(segments,starts):
    segments=np.asarray(segments,float).reshape(-1,2)
    if not len(segments):return np.zeros(len(starts))
    segments=segments[np.argsort(segments[:,0],kind='stable')]
    lo,hi=segments.T
    assert (hi>lo).all() and (lo[1:]>=hi[:-1]-1e-6).all()
    prefix=np.r_[0.,np.cumsum(hi-lo)]
    def integral(t):
        j=np.searchsorted(hi,t,side='right')
        return prefix[j]+np.clip(t-lo[np.minimum(j,len(lo)-1)],0,np.where(j<len(lo),hi[np.minimum(j,len(lo)-1)]-lo[np.minimum(j,len(lo)-1)],0))
    return np.clip(integral(starts+50)-integral(starts+40),0,10)


def manual_row(starts,duration,known,asleep,events,tst,old,decode,target_fn,*,registered_targets=None):
    starts=np.asarray(starts,np.int64)
    pairs=np.asarray(sorted(events),float).reshape(-1,2)
    on,end=pairs.T
    ks,ms=exposure(known,starts),exposure(asleep,starts)
    valid=ks>=10-1e-6;sleeping=ms>=5-1e-6
    intervals=np.column_stack((starts+40,starts+50))[valid]
    selected=intervals[sleeping[valid]]
    target=source_targets(on,end,duration,starts,target_fn)
    pred=decode(intervals,target[valid].astype(float),sleeping[valid].astype(float),duration,THRESHOLD,include_clusters=True)
    denom=pred['predicted_sleep_seconds']
    assert np.isclose(denom,old['manual_sleep_s'])
    assert np.isclose(ms[valid].sum(),old['exact_sleep_observed_s'])
    assert len(starts)*10==old['qc_observed_s'] and valid.sum()*10==old['known_observed_s']
    assert len(events)==old['full_events'] and np.isclose(tst,old['full_sleep_s'])
    assert np.isclose(len(events)*3600/tst,old['source_full'])
    assert int(_contains(intervals,on).sum())==old['events_observed']
    assert int(_contains(selected,on).sum())==old['events_observed_sleep']
    assert np.isclose(old['manual_count']*3600/denom,old['manual'])
    direct=dict(onset_sleep=int(_contains(selected,on).sum()),intersects_sleep=int(_visible(selected,on,end).sum()),
                onset_all_known=int(_contains(intervals,on).sum()),midpoint_sleep=int(_contains(selected,(on+end)/2).sum()))
    values=dict(automatic=old['auto_all'],manual_sleep_previous=old['manual'],model_window_clusters=old['manual'],source_window_clusters=pred['predicted_ahi'])
    for key,n in direct.items():values['source_event_'+key]=n*3600/denom if denom else None
    clusters=np.array([[c['start_seconds'],c['end_seconds']] for c in pred['clusters']],float).reshape(-1,2)
    registered_audit={}
    if registered_targets is not None:
        registered_targets=np.asarray(registered_targets)
        assert registered_targets.shape==target.shape
        known_registered=registered_targets>=0
        mismatch=known_registered&(target!=registered_targets)
        registered_audit=dict(known_windows=int(known_registered.sum()),
                              unknown_windows=int((~known_registered).sum()),
                              unknown_among_manual_sleep_windows=int((~known_registered&valid&sleeping).sum()),
                              different_known_labels=int(mismatch.sum()))
    return dict(reference_ahi=old['reference'],reference_grade=old['reference_grade'],
        full_events=len(events),full_sleep_seconds=float(tst),duration_seconds=int(duration),
        ahi=values,grade={k:grade(v) for k,v in values.items()},
        counts=dict(model_window_clusters=old['manual_count'],source_window_clusters=pred['predicted_event_count'],**direct),
        count_differences=dict(source_window_minus_source_onset=pred['predicted_event_count']-direct['onset_sleep'],
            source_window_minus_source_intersection=pred['predicted_event_count']-direct['intersects_sleep'],
            model_window_minus_source_window=old['manual_count']-pred['predicted_event_count'],
            model_window_minus_source_intersection=old['manual_count']-direct['intersects_sleep']),
        exposure=dict(qc_windows=len(starts),stage_known_windows=int(valid.sum()),common_known_windows=int(valid.sum()),
            common_known_sleep_windows=int((valid&sleeping).sum()),common_known_sleep_seconds=denom,
            exact_manual_sleep_seconds=float(ms[valid].sum()),common_known_center_seconds=int(valid.sum())*10,
            source_positive_windows=int(target[valid].sum()),source_positive_sleep_windows=int(target[valid&sleeping].sum())),
        boundaries=dict(visible_event_onset_outside=direct['intersects_sleep']-direct['onset_sleep'],
                        onset_vs_intersection_count_delta=direct['intersects_sleep']-direct['onset_sleep']),
        source_window_graph=overlap_graph(on,end,selected,clusters),model_window_graph={},
        model_window_graph_available=False,target_validation=registered_audit,
        model_source='Pinned prior per-night counts; probabilities were not retained. Model values are not recomputed from fabricated scores.',
        reference_definition='Source sleep-event-list geometric diagnostic on the original manually staged observation range; original training unknown labels remain a separate audit.')


def add_original_label_readout(row,starts,duration,known,asleep,events,decode,target_fn,registered_targets=None):
    """Keep all original A/H intervals in window labels, then gate by sleep."""
    spans=np.asarray(sorted(events),float).reshape(-1,2);on,end=spans.T
    ks,ms=exposure(known,starts),exposure(asleep,starts)
    valid=ks>=10-1e-6;sleeping=ms>=5-1e-6
    windows=np.column_stack((starts+40,starts+50))[valid]
    target=source_targets(on,end,duration,starts,target_fn)
    if registered_targets is not None:
        mask=registered_targets>=0
        assert np.array_equal(target[mask],registered_targets[mask]),'ORIGINAL_ALL_AH_LABEL_MISMATCH'
        row['target_validation']['original_all_AH_known_compared']=int(mask.sum())
        row['target_validation']['original_all_AH_known_mismatches']=0
    pred=decode(windows,target[valid].astype(float),sleeping[valid].astype(float),duration,THRESHOLD,include_clusters=True)
    assert pred['predicted_sleep_seconds']==row['exposure']['common_known_sleep_seconds']
    key='original_all_AH_window_clusters'
    row['ahi'][key]=pred['predicted_ahi'];row['grade'][key]=pred['original_grade']
    row['counts'][key]=pred['predicted_event_count']
    row['counts']['all_source_AH_intervals_before_reference_sleep_filter']=len(events)
    clusters=np.array([[c['start_seconds'],c['end_seconds']] for c in pred['clusters']],float).reshape(-1,2)
    row['original_all_AH_window_graph']=overlap_graph(on,end,windows[sleeping[valid]],clusters)
    row['original_window_label_scope']='All original A/H intervals, including rows marked Wake, are rasterized before manual-sleep gating. AHI reference event selection remains unchanged.'


def india(decode,target_fn,limit):
    sys.path.insert(0,str(PREV/'spain_india'))
    import prepare_india
    old=load(OLD/'india_private.json')
    lookup={key:{r['record_id']:r for r in group} for key,group in old.items()}
    result=defaultdict(list)
    for i,(rid,native,reg,_,official) in enumerate(prepare_india.roster()[:limit],1):
        source_file=DATA/f'qc/isleeps_details/{rid}_labels.json';source=load(source_file)
        assert source['stage_grid_max_error_seconds']<1e-4
        expected=native.get('XLSX_sha256') or native['xlsx_sha256']
        assert sha(prepare_india.RAW/(rid+'.xlsx'))==expected
        known=[];asleep=[]
        for stage in source['stage_rows']:
            pair=(stage['onset_seconds'],stage['onset_seconds']+stage['duration_seconds'])
            if stage['stage5']>=0:known.append(pair)
            if stage['stage5']>0:asleep.append(pair)
        positive_names={'Hypopnea','Central Hypopnea','Obstructive Hypopnea','Central Apnea','Mixed Apnea','Obstructive Apnea'}
        all_events=[(e['onset_seconds'],e['end_seconds']) for e in source['event_rows'] if e['event_name'] in positive_names]
        events=[(e['onset_seconds'],e['end_seconds']) for e in source['event_rows']
                if e['event_name'] in positive_names and e['source_sleep_stage'] in {'N1','N2','N3','N4','REM'}]
        tst=sum(b-a for a,b in asleep);duration=int(reg['signal_duration_seconds'])
        plan=DS/reg['plan_path'];assert sha(plan)==reg['plan_sha256']
        with np.load(plan) as original,np.load(prepare_india.CACHE/(rid+'.npz')) as alt:
            for sensor in ['pressure','thermal']:
                starts=alt[sensor+'_starts']
                assert np.array_equal(starts,original['input_starts_seconds'])
                prior=lookup['India_worksheet_'+sensor][rid]
                row=manual_row(starts,duration,known,asleep,events,tst,prior,decode,target_fn,
                               registered_targets=original['respiratory_target'])
                add_original_label_readout(row,starts,duration,known,asleep,all_events,decode,target_fn,original['respiratory_target'])
                row.update(record_id=rid,view=sensor,binding=dict(xlsx_sha256=expected,
                    decoded_labels_sha256=sha(source_file),registered_plan_sha256=sha(plan),
                    prior_manual_results_sha256=sha(OLD/'india_private.json')))
                result['India_worksheet_'+sensor].append(row)
                write(HERE/'private/other/india'/(rid+'_'+sensor+'.json'),row)
                if official is not None:
                    expected_official=lookup['India_official_'+sensor][rid]
                    assert official==expected_official['reference']
                    off=copy.deepcopy(row);off['reference_ahi']=official;off['reference_grade']=grade(official)
                    result['India_official_'+sensor].append(off)
        if i%10==0 or i==min(limit,88):print('India',i,flush=True)
    if limit>=88:
        assert [len(result['India_'+source+'_pressure']) for source in ['official','worksheet']]==[83,88]
    return result


def registry():
    return {(r['dataset_id'],r['record_id']):r for sub in ['', 'additional_v1','remaining_v1']
            for r in rows(DS/'experiment_ready'/sub/'inference_registry.jsonl')}


def iran(decode,target_fn,limit):
    sys.path.insert(0,str(PREV/'other'))
    from insomnia_reference import SLEEP,EVENTS,AMBIGUOUS,stamp
    prior=load(OLD/'iran_private.json')
    lookup={k:{r['record_id']:r for r in v} for k,v in prior.items()}
    fixed=list(lookup['Iran_aligned_pressure']);assert len(fixed)==66
    clock={r['subject_id']:r for r in rows(DATA/'qc/respiration_insomnia/adapter_record_registry.jsonl')}
    source=defaultdict(dict)
    for row in rows(DATA/'qc/respiration_insomnia/decoded_labels.jsonl'):
        if row['kind'] in ['flow_events','stages']:source[row['subject_id']][row['kind']]=row
    regs=registry();refs=load(PREV/'other/insomnia_reference.private.json');answer=defaultdict(list)
    for i,rid in enumerate(fixed[:limit],1):
        c=clock[rid];ref=refs[rid];rec=source[rid]
        assert c['alignment_status']=='accepted' and c['time_uncertainty_s']<=2 and not ref['stage_disagreements']
        shifts=c['all_source_clock_to_mat_offsets_s']
        for kind in ['stages','flow_events']:
            delta=(stamp(rec[kind]['start_time'])-stamp(c['reference_spo2_start_time'])).total_seconds()
            assert abs(delta)<=120 and shifts[kind]==delta+c['txt_time_to_mat_shift_s']
        assert c['exact_fraction']>=.98 and min(c['quarter_exact_fractions'])>=.95
        known=[];asleep=[];srows=rec['stages']['rows']
        for stage in srows:
            a=stage['onset_s']+shifts['stages'];span=(a,a+30)
            if stage['label'] not in AMBIGUOUS:known.append(span)
            if stage['label'] in SLEEP:asleep.append(span)
        tst=sum(b-a for a,b in asleep);base=srows[0]['onset_s']+shifts['stages']
        all_events=set();selected=set()
        for event in rec['flow_events']['rows']:
            if event['event_type'] not in EVENTS:continue
            a=event['onset_s']+shifts['flow_events'];pair=(a,a+event['duration_s']);all_events.add(pair)
            aligned=srows[int(np.floor((a-base)/30))]['label'];stage=event.get('event_stage')
            if stage not in SLEEP|{'Wake'}:stage=aligned
            if stage in SLEEP:selected.add(pair)
        assert len(selected)==ref['sleep'] and np.isclose(tst,ref['tst'])
        reg=regs['respiration_insomnia',rid];duration=int(reg['duration_seconds'])
        plan=DS/reg['plan_path'];assert sha(plan)==reg['plan_sha256']
        for sensor in ['pressure','thermal']:
            path=plan if sensor=='thermal' else PREV/f'other/private_pressure_inputs/{rid}.npz'
            with np.load(path) as z:starts=z['input_starts_seconds'] if sensor=='thermal' else z['starts']
            old=lookup['Iran_aligned_'+sensor][rid]
            row=manual_row(starts,duration,known,asleep,selected,tst,old,decode,target_fn)
            add_original_label_readout(row,starts,duration,known,asleep,all_events,decode,target_fn)
            row.update(record_id=rid,view=sensor,binding=dict(plan_sha256=sha(path),
                clock_registry_sha256=sha(DATA/'qc/respiration_insomnia/adapter_record_registry.jsonl'),
                decoded_label_sha256=sha(DATA/'qc/respiration_insomnia/decoded_labels.jsonl'),
                prior_manual_result_sha256=sha(OLD/'iran_private.json')))
            row['clock_uncertainty_seconds']=c['time_uncertainty_s']
            answer['Iran_aligned_'+sensor].append(row)
            write(HERE/'private/other/iran'/(rid+'_'+sensor+'.json'),row)
        if i%10==0 or i==min(limit,66):print('Iran',i,flush=True)
    return answer


def ipa(decode,target_fn,limit):
    sys.path.insert(0,str(PREV/'other'))
    from ipa_reference import POS,SLEEP
    prior=load(OLD/'ipa_private.json');lookup={r['record_id']:r for group in prior.values() for r in group}
    fixed=set(lookup);assert len(fixed)==10
    sources=defaultdict(list)
    source_file=DS/'experiment_ready/additional_v1/evidence/psg_exact_intervals.jsonl'
    for row in rows(source_file):
        if row['record_id'] in fixed and (row['reference']=='clinical_context' or row['reference'].startswith('manual:')):
            sources[row['record_id']].append(row)
    answer=defaultdict(list);regs=registry()
    for i,rid in enumerate(sorted(fixed)[:limit],1):
        reg=regs['PSG_IPA',rid];old=lookup[rid]
        plan=DS/reg['plan_path'];assert sha(plan)==reg['plan_sha256']
        duration=int(reg['duration_seconds'])
        with np.load(plan) as z:starts=z['input_starts_seconds']
        rater_rows=[]
        for src in sources[rid]:
            spans={(item['label'],item['start_sample32']/32,item['end_sample32']/32) for item in src['rows']}
            off,=[a for l,a,b in spans if l=='Lights off'];on,=[a for l,a,b in spans if l=='Lights on']
            stage=[(l,max(a,off),min(b,on)) for l,a,b in spans if l in SLEEP|{'Sleep stage W'} and min(b,on)>max(a,off)]
            known=[(a,b) for _,a,b in stage];asleep=[(a,b) for l,a,b in stage if l in SLEEP]
            events={(a,b) for l,a,b in spans if l.lower() in POS};tst=sum(b-a for a,b in asleep)
            onsets=np.array(sorted(a for a,b in events))
            ks,ms=exposure(known,starts),exposure(asleep,starts)
            interval=np.column_stack((starts+40,starts+50))[ks>=10-1e-6]
            selected=interval[ms[ks>=10-1e-6]>=5-1e-6]
            expected=dict(old,full_events=len(events),source_full=len(events)*3600/tst,
                reference=len(events)*3600/tst,reference_grade=grade(len(events)*3600/tst),
                events_observed=int(_contains(interval,onsets).sum()),events_observed_sleep=int(_contains(selected,onsets).sum()))
            row=manual_row(starts,duration,known,asleep,events,tst,expected,decode,target_fn)
            add_original_label_readout(row,starts,duration,known,asleep,events,decode,target_fn)
            row.update(record_id=rid,rater=src['reference'])
            rater_rows.append(row)
        expected_raters=12 if 'Respiration' in rid else 1
        assert len(rater_rows)==expected_raters
        for r in rater_rows:assert r['exposure']==rater_rows[0]['exposure'] or r['exposure']['common_known_sleep_seconds']==rater_rows[0]['exposure']['common_known_sleep_seconds']
        combined=copy.deepcopy(rater_rows[0])
        for field in ['reference_ahi','full_events']:
            combined[field]=float(np.median([r[field] for r in rater_rows]))
        combined['reference_grade']=grade(combined['reference_ahi'])
        assert np.isclose(combined['reference_ahi'],old['reference']) and combined['reference_grade']==old['reference_grade']
        assert combined['full_events']==old['full_events']
        for field in ['ahi','counts','count_differences','boundaries','exposure']:
            combined[field]={k:float(np.median([r[field][k] for r in rater_rows])) if rater_rows[0][field][k] is not None else None for k in rater_rows[0][field]}
        combined['grade']={k:grade(v) for k,v in combined['ahi'].items()}
        assert combined['counts']['onset_all_known']==old['events_observed']
        assert combined['counts']['onset_sleep']==old['events_observed_sleep']
        if expected_raters>1:
            combined['source_window_graph']={};combined['original_all_AH_window_graph']={}
        combined['rater']='clinical_context' if expected_raters==1 else 'median_of_12_independent_readouts'
        combined['rater_count']=expected_raters
        combined['source_window_readout_kind']='Each rater is rasterized and decoded separately; take the median resulting AHI. Never union rater labels.'
        combined['source_window_rater_range']=[min(r['ahi']['source_window_clusters'] for r in rater_rows),max(r['ahi']['source_window_clusters'] for r in rater_rows)]
        combined['binding']=dict(plan_sha256=sha(plan),exact_source_intervals_sha256=sha(source_file),prior_manual_result_sha256=sha(OLD/'ipa_private.json'))
        group='IPA_panel' if expected_raters>1 else 'IPA_clinical'
        answer[group].append(combined)
        write(HERE/'private/other/ipa'/(rid+'.json'),combined)
        write(HERE/'private/other/ipa'/(rid+'_raters.json'),rater_rows)
        print('IPA',i,expected_raters,flush=True)
    return answer


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dataset',choices=['india','iran','ipa'],default='india')
    p.add_argument('--limit',type=int,default=1000000)
    args=p.parse_args()
    decode,target_fn,identity=load_frozen_release(MODEL)
    data={'india':india,'iran':iran,'ipa':ipa}[args.dataset](decode,target_fn,args.limit)
    output=dict(dataset=args.dataset,frozen=identity,groups={k:summarize(v) for k,v in data.items()},
                cached_model_only=True,model_event_overlap_graph_available=False,
                method='Original manually staged observation scope; exact 32 Hz source event-list diagnostic. No model retraining or new inference.')
    for key,records in data.items():
        total=Counter()
        for row in records:total.update(row['original_all_AH_window_graph'])
        output['groups'][key]['original_all_AH_window_graph_totals']=dict(total)
    write(HERE/('other_'+args.dataset+'_aggregate.json'),output)


if __name__=='__main__':main()

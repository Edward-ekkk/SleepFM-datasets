"""Compare existing adjusted XML event counts with frozen readouts, without signals.

Full-night counts / the previously verified complete manual TST are a distinct
diagnostic from observed-window HDF readouts. No clinical requalification occurs.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import time
import traceback
import xml.etree.ElementTree as ET
import numpy as np

HERE=Path(__file__).resolve().parent
DATA=Path('/path/to/project/sah/data')
SHHS=Path('/path/to/project/data/shhs/polysomnography/annotations-events-nsrr')
AH={'hypopnea','obstructive apnea','central apnea','mixed apnea','apnea'}
METHODS=['original_auto','manual_sleep','hdf_window_oracle','hdf_count_full_sleep','adjusted_direct_full_sleep','raw_direct_full_sleep',
         'raw_unique_type_full_sleep','raw_unique_interval_full_sleep','adjusted_unique_type_full_sleep','adjusted_unique_interval_full_sleep']
SEED=20261205

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def grade(v):return -1 if v is None else int(np.searchsorted([5.,15.,30.],v,side='right'))
def dump(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=Path(str(p)+'.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n');tmp.replace(p)
def events(b,invalid_unsure=None):
    out=[]
    for node in ET.fromstring(b).findall('.//ScoredEvent'):
        kind=(node.findtext('EventConcept') or '').split('|')[0].strip().lower()
        if kind not in AH|{'unsure'}:continue
        start=float(node.findtext('Start'));duration=float(node.findtext('Duration'))
        if not(np.isfinite(start+duration) and start>=0 and duration>0):
            if kind=='unsure' and invalid_unsure is not None:
                invalid_unsure.append((kind,start,duration));continue
            raise ValueError('INVALID_EVENT_TIMING:'+kind)
        out.append((kind,start,duration))
    return out

def check(row):
    rid,c=row['record_id'],row['cohort']
    assert row['raw_source_analysis'] is not None
    rawpath=SHHS/c/(rid+'-nsrr.xml') if c.startswith('shhs') else Path(row['receipts']['label_provenance']['provenance']['sources']['NSRR_XML']['path'])
    adjpath=DATA/c/'xml_adjusted/xml_adjusted_aasm_3pct_or_arousal'/(rid+'-nsrr-adjusted.xml')
    rb=rawpath.read_bytes();ab=adjpath.read_bytes()
    assert hashlib.sha256(rb).hexdigest()==row['raw_audit']['nsrr_sha256']
    invalid_unsure=[]
    raw,adj=events(rb,invalid_unsure=invalid_unsure),events(ab)
    rawAH=Counter(x for x in raw if x[0] in AH);adjAH=Counter(x for x in adj if x[0] in AH)
    rawtimes=Counter((s,d) for _,s,d in raw)
    rawAHtimes=Counter((s,d) for k,s,d in raw if k in AH)
    adjtimes=Counter((s,d) for _,s,d in adj if _ in AH)
    rawhyp=Counter((s,d) for k,s,d in raw if k=='hypopnea')
    adjhyp=Counter((s,d) for k,s,d in adj if k=='hypopnea')
    unsure=Counter((s,d) for k,s,d in raw if k=='unsure')
    converted=(adjhyp-rawhyp)&unsure
    full=float(row['raw_audit']['full_manual_sleep_seconds']);assert full>0
    nr,na=sum(rawAH.values()),sum(adjAH.values())
    assert nr==row['raw_audit']['source_event_count']
    assert abs(nr*3600/full-row['raw_source_analysis']['reference_ahi'])<1e-9
    stats=dict(raw_named_AH=nr,adjusted_named_AH=na,raw_unsure=sum(unsure.values()),
               raw_hypopnea_removed=sum((rawhyp-adjhyp).values()),unsure_converted_to_hypopnea=sum(converted.values()),
               raw_apnea_removed=sum(v for (k,s,d),v in (rawAH-adjAH).items() if k!='hypopnea'),
               named_AH_added_without_identical_raw_named_AH=sum((adjAH-rawAH).values()),
               adjusted_interval_without_identical_raw_candidate=sum((adjtimes-rawtimes).values()),
               adjusted_category_changed_on_existing_interval=sum(v for (k,s,d),v in (adjAH-rawAH).items() if (s,d) in rawtimes),
               added_hypopnea_without_identical_raw_hypopnea_or_unsure=sum(((adjhyp-rawhyp)-unsure).values()),
               duplicate_raw_named_events=nr-len(rawAH),duplicate_adjusted_named_events=na-len(adjAH),
               duplicate_raw_named_intervals=nr-len(rawAHtimes),duplicate_adjusted_named_intervals=na-len(adjtimes),
               invalid_raw_unsure_excluded_from_candidate_analysis=len(invalid_unsure))
    vals={k:row[k] for k in ['original_auto','manual_sleep','hdf_window_oracle']}
    vals.update(hdf_count_full_sleep=row['counts']['hdf_window_oracle']*3600/full,
                adjusted_direct_full_sleep=na*3600/full,raw_direct_full_sleep=nr*3600/full,
                raw_unique_type_full_sleep=len(rawAH)*3600/full,raw_unique_interval_full_sleep=len(rawAHtimes)*3600/full,
                adjusted_unique_type_full_sleep=len(adjAH)*3600/full,adjusted_unique_interval_full_sleep=len(adjtimes)*3600/full)
    return dict(record_id=rid,canonical_person_id=row['canonical_person_id'],cohort=c,status='PASS',
                official_reference=row['official_reference'],readouts=vals,counts=stats,
                raw_categories=dict(Counter(x[0] for x in raw)),adjusted_categories=dict(Counter(x[0] for x in adj)),
                full_sleep_seconds=full,observed_sleep_seconds=row['sleep_seconds']['manual'],
                hdf_window_event_count=row['counts']['hdf_window_oracle'],
                invalid_raw_unsure=invalid_unsure,
                raw_xml_sha256=hashlib.sha256(rb).hexdigest(),adjusted_xml_sha256=hashlib.sha256(ab).hexdigest())

def summarize(rows):
    eligible=[r for r in rows if r['official_reference']['available']]
    valid=[r for r in eligible if r['status']=='PASS']
    n=len(eligible);nv=len(valid)
    result=dict(registered_nights=len(rows),official_reference_nights=n,eligible_successful_nights=nv,
                unreadable_or_failed=len(rows)-sum(r['status']=='PASS' for r in rows),
                failures=dict(Counter(r.get('error_type') for r in rows if r['status']!='PASS')))
    if not nv:return result
    people,pi=np.unique([r['canonical_person_id'] for r in eligible],return_inverse=True)
    pcnt=np.bincount(pi,minlength=len(people));rng=np.random.default_rng(SEED)
    boot=rng.integers(0,len(people),size=(2000,len(people)));den=pcnt[boot].sum(axis=1)
    # Failures stay in the fixed official roster as failed predictions.
    ref=np.array([r['official_reference']['grade'] for r in eligible]);refahi=np.array([r['official_reference']['ahi'] for r in eligible])
    official={};person_correct={}
    for k in METHODS:
        arr=np.array([r['readouts'][k] if r['status']=='PASS' else np.nan for r in eligible])
        pred=np.array([grade(float(v)) if np.isfinite(v) else -1 for v in arr]);correct=pred==ref
        cm=np.zeros((4,5),int);np.add.at(cm,(ref,np.where(pred<0,4,pred)),1)
        pp=np.bincount(pi,weights=correct,minlength=len(people));person_correct[k]=pp
        accuracies=pp[boot].sum(axis=1)/den
        error=arr-refahi;ok=np.isfinite(error)
        official[k]=dict(n=n,valid=int(ok.sum()),correct=int(correct.sum()),acc=float(correct.sum()/n),
            accuracy_cluster_bootstrap_95ci=np.percentile(accuracies,[2.5,97.5]).tolist(),
            ahi_mae=float(np.abs(error[ok]).mean()),ahi_bias=float(error[ok].mean()),
            confusion_reference_by_prediction_with_failure=cm.tolist())
    result['against_official_reference']=official
    # Same successful nights, explicitly separate reference agreement diagnostics.
    result['pairwise_reference_agreement']={}
    for ak,bk in [('adjusted_direct_full_sleep','raw_direct_full_sleep'),('hdf_window_oracle','adjusted_direct_full_sleep'),('hdf_count_full_sleep','adjusted_direct_full_sleep'),
                  ('raw_unique_type_full_sleep','raw_direct_full_sleep'),('raw_unique_interval_full_sleep','raw_direct_full_sleep'),
                  ('adjusted_unique_type_full_sleep','adjusted_direct_full_sleep'),('adjusted_unique_interval_full_sleep','adjusted_direct_full_sleep')]:
        a=np.array([r['readouts'][ak] for r in valid]);b=np.array([r['readouts'][bk] for r in valid])
        result['pairwise_reference_agreement'][ak+'_vs_'+bk]=dict(n=nv,grade_agree=int(sum(grade(x)==grade(y) for x,y in zip(a,b))),
            grade_agreement=float(np.mean([grade(x)==grade(y) for x,y in zip(a,b)])),ahi_mean_abs_difference=float(np.abs(a-b).mean()),mean_signed_ahi_difference=float((a-b).mean()))
    result['paired_accuracy_changes_pp']={}
    for ak,bk in [('adjusted_direct_full_sleep','raw_direct_full_sleep'),('hdf_window_oracle','adjusted_direct_full_sleep'),('hdf_count_full_sleep','adjusted_direct_full_sleep'),('hdf_window_oracle','hdf_count_full_sleep')]:
        dif=100*(person_correct[ak]-person_correct[bk]);boots=dif[boot].sum(axis=1)/den
        result['paired_accuracy_changes_pp'][ak+'_minus_'+bk]=dict(value=float(dif.sum()/n),cluster_bootstrap_95ci=np.percentile(boots,[2.5,97.5]).tolist())
    result['event_change_counts']={k:sum(r['counts'].get(k,0) for r in valid) for k in sorted({k for r in valid for k in r['counts']})}
    result['raw_event_categories']=dict(sum((Counter(r['raw_categories']) for r in valid),Counter()))
    result['adjusted_event_categories']=dict(sum((Counter(r['adjusted_categories']) for r in valid),Counter()))
    for label,fun in [('hdf_minus_adjusted_event_count',lambda r:r['hdf_window_event_count']-r['counts']['adjusted_named_AH']),
                      ('observed_sleep_fraction',lambda r:r['observed_sleep_seconds']/r['full_sleep_seconds'])]:
        a=np.array([fun(r) for r in valid]);result[label]=dict(mean=float(a.mean()),median=float(np.median(a)),p05=float(np.percentile(a,5)),p95=float(np.percentile(a,95)))
    result['participant_count']=len(people)
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--cohort',default='mesa');ap.add_argument('--limit',type=int,default=0);args=ap.parse_args()
    start=time.time();src=HERE/'private/both_rows.jsonl';rows=[json.loads(s) for s in src.read_text().splitlines()]
    rows=[r for r in rows if args.cohort=='all' or r['cohort']==args.cohort]
    if args.limit:rows=rows[:args.limit]
    tag=args.cohort+('_pilot' if args.limit else '')
    outpath=HERE/'private'/('adjusted_direct_'+tag+'.jsonl');allout=[]
    with outpath.open('w') as f:
        for i,row in enumerate(rows):
            try:r=check(row)
            except Exception as e:r=dict(record_id=row['record_id'],canonical_person_id=row['canonical_person_id'],cohort=row['cohort'],official_reference=row['official_reference'],status='FAIL',error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc())
            f.write(json.dumps(r,allow_nan=False)+'\n');allout.append(r)
            if (i+1)%200==0:print(json.dumps(dict(done=i+1,total=len(rows),elapsed_s=round(time.time()-start,2))),flush=True)
    groups=defaultdict(list)
    for r in allout:
        groups[r['cohort']].append(r)
        if args.cohort=='all':groups['SHHS_development' if r['cohort'].startswith('shhs') else 'MESA_MrOS_pooled'].append(r)
    out=dict(schema='adjusted_xml_direct_ahi_diagnostic_v1',source_rows_sha256=sha(src),script_sha256=sha(__file__),private_rows_sha256=sha(outpath),
             elapsed_seconds=time.time()-start,scope=dict(requested=args.cohort,pilot_limit=args.limit,registered_nights=len(rows),failed=sum(r['status']!='PASS' for r in allout)),
             groups={k:summarize(v) for k,v in groups.items()},
             definitions=dict(adjusted_direct_full_sleep='Count all existing adjusted XML named apnea/hypopnea events / previously verified complete manual TST * 3600.',
                raw_direct_full_sleep='Count all original NSRR XML named apnea/hypopnea events, excluding Unsure / same complete manual TST * 3600.',
                hdf_window_oracle='Existing frozen HDF positive 10-second window labels through unchanged decoder, manual sleep gating and observed 10-second-bin TST.',
                hdf_count_full_sleep='Same HDF decoded event count divided by complete manual TST; numerator still observed-window scope.'),
             limitations=['Existing adjusted XML are project-derived labels, not newly adjudicated clinical events. Historical generator execution hash remains unproven.',
                'Adjusted direct full-night vs HDF observed-window contrasts combine coverage, window labels, sleep gating and merging; they alone do not isolate event merging.',
                'No raw signals, GPU, retraining, test-set threshold changes, or protected outcomes were used.',
                'Paired changes are diagnostics and cannot be added as independent causal contributions.'],
             bootstrap=dict(unit='canonical participant',replicates=2000,seed=SEED))
    out['definitions'].update(raw_unique_type_full_sleep='Raw named A/H, unique exact (category,start,duration) within night, divided by complete manual TST.',
         raw_unique_interval_full_sleep='Raw named A/H, unique exact (start,duration) within night across categories, divided by complete manual TST.',
         adjusted_unique_type_full_sleep='Adjusted named A/H, unique exact (category,start,duration) within night, divided by complete manual TST.',
         adjusted_unique_interval_full_sleep='Adjusted named A/H, unique exact (start,duration) within night across categories, divided by complete manual TST.')
    dest=HERE/('adjusted_direct_attribution_'+tag+'.json');dump(dest,out)
    print(json.dumps(dict(output=dest.name,scope=out['scope'],groups={k:{m:round(s['acc']*100,3) for m,s in v.get('against_official_reference',{}).items()} for k,v in out['groups'].items()})),flush=True)

if __name__=='__main__':main()

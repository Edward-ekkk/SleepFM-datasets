"""Paired AHI readouts using the identical frozen respiratory probabilities."""
from functools import lru_cache
import importlib.util
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
for folder in (HERE, HERE.parent/'ahi_external_20261205', HERE.parent):
    if (folder/'frozen_night.py').is_file():
        sys.path.insert(0,str(folder));break
from frozen_night import DEFAULT_RELEASE, THRESHOLD, FrozenNight, verify


@lru_cache
def decoder():
    relative=Path('code/timebase_window_current_v1/inference.py')
    paths=[Path(DEFAULT_RELEASE)/relative,HERE.parent/'overnight_20261205_0420/isleeps/model_local'/relative]
    if 'timebase_window_current_v1.inference' in sys.modules:
        paths.insert(0,Path(sys.modules['timebase_window_current_v1.inference'].__file__))
    path=next(p for p in paths if p.is_file())
    verify(path,'f3da2d4802f8ef1cbd9fa3c2266a4fe16eeda384155929407586288593984f09')
    spec=importlib.util.spec_from_file_location('_pinned_night_readout',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.point_prediction


class WindowScores(FrozenNight):
    """Keep original inference batches and precision; expose the pre-decoder probabilities."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.point_prediction=lambda intervals,resp,sleep,duration,threshold:(resp,sleep)


def grade(ahi):
    return None if ahi is None else int(np.searchsorted([5.,15.,30.],ahi,side='right'))


def diagnose(model,x,starts,duration_seconds,known_seconds,sleep_seconds,event_onsets,full_sleep_seconds,reference_ahi=None):
    resp,sleep=model.score(x,starts,duration_seconds)
    return diagnose_scores(starts,resp,sleep,duration_seconds,known_seconds,sleep_seconds,event_onsets,full_sleep_seconds,reference_ahi)


def diagnose_scores(starts,resp_prob,sleep_prob,duration_seconds,known_seconds,sleep_seconds,event_onsets,full_sleep_seconds,reference_ahi=None):
    starts=np.asarray(starts); rp=np.asarray(resp_prob);sp=np.asarray(sleep_prob)
    known_s=np.asarray(known_seconds,float);manual_s=np.asarray(sleep_seconds,float)
    ev=np.sort(np.asarray(event_onsets,float));eps=1e-6
    if not (known_s.shape==manual_s.shape==starts.shape==rp.shape==sp.shape and starts.ndim==1):raise ValueError('misaligned arrays')
    if not (np.isfinite(known_s).all() and np.isfinite(manual_s).all() and np.all((known_s>=-eps)&(known_s<=10+eps)&(manual_s>=-eps)&(manual_s<=known_s+eps))):raise ValueError('invalid sleep exposure')
    if not (np.isfinite(ev).all() and ev.ndim==1 and np.isfinite(full_sleep_seconds) and 0<full_sleep_seconds<=duration_seconds+31):raise ValueError('invalid source reference')
    intervals=np.column_stack((starts+40,starts+50));known=known_s>=10-eps;asleep=manual_s[known]>=5-eps
    read=decoder()
    a=read(intervals,rp,sp,duration_seconds,THRESHOLD)
    b=read(intervals[known],rp[known],sp[known],duration_seconds,THRESHOLD)
    m=read(intervals[known],rp[known],asleep.astype(float),duration_seconds,THRESHOLD)
    tst=m['predicted_sleep_seconds']; source_ahi=len(ev)*3600/full_sleep_seconds
    ref=source_ahi if reference_ahi is None else float(reference_ahi)
    if not np.isfinite(ref) or ref<0:raise ValueError('invalid reference AHI')
    def count(intervals):
        return int(np.diff(np.searchsorted(ev,intervals),axis=1).sum())
    covered=count(intervals[known]);covered_sleep=count(intervals[known][asleep])
    return dict(auto_all=a['predicted_ahi'],auto_all_grade=a['original_grade'],auto_count=a['predicted_event_count'],auto_sleep_s=a['predicted_sleep_seconds'],
                auto_known=b['predicted_ahi'],auto_known_count=b['predicted_event_count'],auto_known_sleep_s=b['predicted_sleep_seconds'],
                denom_only=b['predicted_event_count']*3600/tst if tst else None,manual=m['predicted_ahi'],manual_grade=m['original_grade'],manual_count=m['predicted_event_count'],manual_sleep_s=tst,
                oracle_observed=covered*3600/tst if tst else None,source_full=source_ahi,reference=ref,reference_grade=grade(ref),
                full_sleep_s=float(full_sleep_seconds),exact_sleep_observed_s=float(manual_s[known].sum()),qc_observed_s=float(len(starts)*10),known_observed_s=float(known.sum()*10),
                full_events=len(ev),events_observed=covered,events_observed_sleep=covered_sleep,events_observed_any_qc=count(intervals),
                auto_failure=a['failure_reasons'],manual_failure=m['failure_reasons'])


STEPS=('auto_all','auto_known','denom_only','manual','oracle_observed','source_full','reference')


def distribution(values):
    x=np.asarray(values,float)
    if not len(x):return None
    return dict(mean=float(x.mean()),median=float(np.median(x)),q1=float(np.percentile(x,25)),q3=float(np.percentile(x,75)),mean_abs=float(np.abs(x).mean()),median_abs=float(np.median(np.abs(x))))


def metrics(rows,key):
    usable=[r for r in rows if r[key] is not None];ref=np.array([r['reference'] for r in usable]);pred=np.array([r[key] for r in usable]);cm=np.zeros((4,4),int)
    for y,h in zip(ref,pred):cm[grade(y),grade(h)]+=1
    return dict(n=len(rows),valid=len(usable),correct=int(cm.trace()),confusion=cm.tolist(),errors_per_hour=distribution(pred-ref))


def summarize(rows):
    rows=list(rows);common=[r for r in rows if all(r[k] is not None for k in STEPS)]
    outcome={k:metrics(rows,k) for k in STEPS};paired={k:metrics(common,k) for k in STEPS}
    pieces={}
    for before,after in zip(STEPS,STEPS[1:]):
        diff=np.array([r[before]-r[after] for r in common]);old=np.array([grade(r[before])==r['reference_grade'] for r in common],bool);new=np.array([grade(r[after])==r['reference_grade'] for r in common],bool)
        pieces[before+'_minus_'+after]=dict(delta=distribution(diff),corrected=int(np.sum(~old&new)),worsened=int(np.sum(old&~new)))
    if common:
        for r in common:assert np.isclose(sum(r[u]-r[v] for u,v in zip(STEPS,STEPS[1:])),r['auto_all']-r['reference'])
    def total(a):return sum(r[a] for r in rows)
    def ratio(a,b):return total(a)/total(b) if total(b)>0 else None
    return dict(n=len(rows),common_n=len(common),full_roster=outcome,common=paired,step_differences=pieces,
                coverage=dict(total_source_events=total('full_events'),events_in_known_qc=total('events_observed'),events_in_any_qc=total('events_observed_any_qc'),
                    events_retained=ratio('events_observed','full_events'),sleep_retained=ratio('exact_sleep_observed_s','full_sleep_s'),
                    per_night_sleep_retained=distribution([r['exact_sleep_observed_s']/r['full_sleep_s'] for r in rows])),
                same_scope_counts=dict(predicted_clusters=sum(r['manual_count'] for r in common),annotated_onsets=sum(r['events_observed'] for r in common),
                    predicted_minus_reference_count=distribution([r['manual_count']-r['events_observed'] for r in common]),
                    predicted_minus_manual_tst_hours=distribution([(r['auto_known_sleep_s']-r['manual_sleep_s'])/3600 for r in common])))

"""Same-night sleep counterfactuals and native interval-to-cluster comparisons for MGH."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import monotonic, sleep

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from cache_mgh import OLD, registries
from diagnostics import THRESHOLD, decoder, diagnose_scores, grade, summarize


def cluster_audit(z,row):
    starts=z['starts']; intervals=np.column_stack([starts+40,starts+50]); known=z['known']>=10-1e-6
    asleep=z['sleep'][known]>=5-1e-6
    selected=intervals[known][asleep]
    ref_on=z['onsets']; ref_end=z['ends']
    manual=decoder()(intervals[known],z['rprob'][known],asleep.astype(float),int(z['duration']),THRESHOLD,include_clusters=True)
    assert manual['predicted_event_count']==row['manual_count']
    clusters=np.array([[c['start_seconds'],c['end_seconds']] for c in manual['clusters']],float).reshape(-1,2)
    first=np.searchsorted(selected[:,1],ref_on,side='right')
    visible=np.zeros(len(first),bool);inside=first<len(selected)
    visible[inside]=selected[first[inside],0]<ref_end[inside]
    on=ref_on[visible];end=ref_end[visible]
    # One reference node per original source A/H annotation, even when it
    # extends across a gap. Predicted nodes are the unmodified frozen clusters.
    nr=len(on);npred=len(clusters);parents=np.arange(nr+npred)
    def root(x):
        while x!=parents[x]:
            parents[x]=parents[parents[x]];x=parents[x]
        return int(x)
    lo=np.searchsorted(clusters[:,1],on,side='right')
    hi=np.searchsorted(clusters[:,0],end,side='left')
    edges=0
    for index,(left,right) in enumerate(zip(lo,hi)):
        for other in range(left,right):
            assert min(end[index],clusters[other,1])>max(on[index],clusters[other,0])
            parents[root(nr+other)]=root(index);edges+=1
    components={}
    for i in range(nr+npred):
        group=components.setdefault(root(i),[0,0]);group[int(i>=nr)]+=1
    counts=Counter()
    for rr,pp in components.values():
        if rr==0: counts['prediction_no_overlap']+=pp
        elif pp==0: counts['annotation_no_overlap']+=rr
        elif rr==pp==1:counts['one_to_one']+=1
        elif rr==1:counts['split_extra']+=pp-1;counts['split_components']+=1
        elif pp==1:counts['merged_missing']+=rr-1;counts['merge_components']+=1
        else:counts['complex_net']+=pp-rr;counts['complex_components']+=1
    assert counts['prediction_no_overlap']-counts['annotation_no_overlap']+counts['split_extra']-counts['merged_missing']+counts['complex_net']==npred-nr
    counts.update(visible_source_intervals=nr, predicted_clusters=npred, submitted_links=edges, full_source_events=len(ref_on),
                  marked_onsets_in_known_qc_centers=row['events_observed'], marked_onsets_in_manually_asleep_centers=row['events_observed_sleep'])
    return dict(counts)


def analyze(rid,old):
    fn=HERE/'private'/(rid+'.npz')
    with np.load(fn,allow_pickle=False) as z:
        row=diagnose_scores(z['starts'],z['rprob'],z['sprob'],int(z['duration']),z['known'],z['sleep'],z['onsets'],float(z['full_sleep']),old['ref']['ahi'])
        assert row['source_full']==old['ref']['ahi'] or abs(row['source_full']-old['ref']['ahi'])<1e-10
        assert row['auto_all']==old['pred']['predicted_ahi'] and row['auto_count']==old['pred']['predicted_event_count'] and row['auto_sleep_s']==old['pred']['predicted_sleep_seconds']
        assert row['reference_grade']==old['ref']['grade'] and row['full_events']==old['ref']['events']
        row['overlap']=cluster_audit(z,row)
    row['sensitivity_stable']=old['ref']['stable'];row['dedup_gate']=old['training_overlap_screen_released']
    return row


def count_components(rows):
    counter=Counter()
    for row in rows:counter.update(row['overlap'])
    return dict(nights=len(rows),components=dict(counter))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--wait-seconds',default=0,type=int)
    p.add_argument('--limit',default=993,type=int)
    a=p.parse_args()
    old={r['rid']:r for r in map(json.loads,(OLD/'mgh/mgh_records.private.jsonl').read_bytes().splitlines())}
    order=[t[0]['record_id'] for t in registries()][:a.limit];rows=[]
    root=HERE/'private_diagnostics';root.mkdir(exist_ok=True)
    for rid in order:
        deadline=monotonic()+a.wait_seconds
        while not (HERE/'private'/(rid+'.npz')).exists() and monotonic()<deadline:sleep(3)
        row=analyze(rid,old[rid]);rows.append(row)
        (root/(rid+'.json')).write_text(json.dumps(row,allow_nan=False)+'\n')
        if len(rows)%100==0:print('recounted',len(rows),flush=True)
    off=[r for r in rows if r['reference_grade']==2 and r['auto_all_grade']==3]
    def transitions(group):
        return {key:[sum(grade(r[key])==k for r in group) for k in range(4)] for key in ['auto_all','denom_only','manual','oracle_observed']}
    if a.limit!=993:
        print('pilot',len(rows),summarize(rows)['common_n']);return
    common=summarize(rows)
    assert common['full_roster']['auto_all']['correct']==503 and len(off)==226
    assert sum(r['full_events'] for r in rows)==114856
    groups=dict(all=common,original_reference_robust=summarize(r for r in rows if r['sensitivity_stable']),
                complete_training_waveform_gate=summarize(r for r in rows if r['dedup_gate']))
    output=dict(source='MGH Challenge 2018',registered=993, groups=groups,
                grade_2_automatically_predicted_3=dict(nights=len(off),transitions=transitions(off),
                    same_scope=summarize(off)['same_scope_counts'],coverage=summarize(off)['coverage']),
                native_event_overlap=dict(rule='A source A/H interval is evaluable for overlap if any part intersects a QC-valid, fully scored target classified as asleep by manual staging. An edge requires positive-duration overlap; touching endpoints do not match. Components are reconciled with no one-to-one forcing. No-overlap counts are relative to released annotations. Source intervals crossing QC gaps may create split components.',
                    all=count_components(rows),automatic_moderate_as_severe=count_components(off)),
                verification=dict(replayed_previously_scored_nights=len(rows),exact_prior_fields=['cluster_count','sleep_seconds','observed_seconds','AHI','grade','status'],
                    total_source_apnea_hypopnea_events=114856, distinct_signal_file_hashes=993))
    assert groups['original_reference_robust']['n']==951 and groups['complete_training_waveform_gate']['n']==8
    out=HERE/'aggregate.json';tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n');tmp.replace(out)
    print('verified',common['n'], 'manual grade correct', common['full_roster']['manual']['correct'],flush=True)


if __name__=='__main__':main()

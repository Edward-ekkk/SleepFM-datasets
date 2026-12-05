"""Descriptive overlap of manual-sleep frozen predictions with separately scored RERA.

Original A/H and RERA intervals come from the same native scoring clock. Distinct
time-overlap counts do not identify the clinical cause of individual predictions.
"""
from collections import Counter
import json
from pathlib import Path
import sys
from time import monotonic,sleep

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from cache_mgh import OLD,POS,registries
from diagnostics import THRESHOLD,decoder


def intersects(query, intervals):
    if not len(intervals):return np.zeros(len(query),bool)
    s,e=intervals.T
    nstarted=np.searchsorted(np.sort(s),query[:,1],side='left')
    nfinished=np.searchsorted(np.sort(e),query[:,0],side='right')
    ans=nstarted-nfinished
    assert np.all(ans>=0)
    return ans>0


def native(rows,names):
    return np.array([[r['onset_sample200']/200,r['end_sample200']/200] for r in rows if r['native_type'] in names]).reshape(-1,2)


def night(rid,event_file):
    events=list(map(json.loads,event_file.read_bytes().splitlines()))
    ah=native(events,POS);rera=native(events,{'arousal_rera'})
    with np.load(HERE/'private'/(rid+'.npz'),allow_pickle=False) as z:
        use=z['known']>=10-1e-6;starts=z['starts'][use];resp=z['rprob'][use];asleep=z['sleep'][use]>=5-1e-6
        a=np.column_stack([starts+40,starts+50]);pred=decoder()(a,resp,asleep.astype(float),int(z['duration']),THRESHOLD,include_clusters=True)
        c=np.array([[r['start_seconds'],r['end_seconds']] for r in pred['clusters']]).reshape(-1,2)
        extra=c[~intersects(c,ah)]
        cells=a[asleep];pred_pos=resp[asleep]>=THRESHOLD
        not_ah=~intersects(cells,ah);rr=intersects(cells,rera)
    return Counter(native_rera=len(rera),clusters=len(c),no_ah_clusters=len(extra),no_ah_clusters_with_rera=int(intersects(extra,rera).sum()),
                   ah_free_sleep_centers_rera=int((not_ah&rr).sum()), ah_free_sleep_centers_other=int((not_ah&~rr).sum()),
                   event_positive_ah_free_centers_rera=int((pred_pos&not_ah&rr).sum()), event_positive_ah_free_centers_other=int((pred_pos&not_ah&~rr).sum()))


def main():
    old={r['rid']:r for r in map(json.loads,(OLD/'mgh/mgh_records.private.jsonl').read_bytes().splitlines())}
    counters={g:Counter() for g in ['all','automatic_moderate_as_severe']}; populations=Counter()
    for reg,audit,sig,plan,ev,stages in registries():
        rid=reg['record_id']; stored=HERE/'private_diagnostics'/(rid+'.json'); deadline=monotonic()+480
        while not stored.exists() and monotonic()<deadline:sleep(3)
        row=json.loads(stored.read_bytes()); c=night(rid,ev)
        assert c['no_ah_clusters']==row['overlap'].get('prediction_no_overlap',0)
        assert c['native_rera']==audit['event_counts'].get('arousal_rera',0)
        subsets=['all']+(['automatic_moderate_as_severe'] if old[rid]['ref']['grade']==2 and old[rid]['pred']['original_grade']==3 else [])
        for k in subsets:counters[k].update(c); populations[k]+=1
    assert populations=={'all':993,'automatic_moderate_as_severe':226} and counters['all']['native_rera']==43820
    groups={}
    for k,v in counters.items():
        groups[k]={'nights':populations[k],**v,'fraction_extra_overlapping_rera':v['no_ah_clusters_with_rera']/v['no_ah_clusters'],
                   'predicted_positive_fraction_on_rera':v['event_positive_ah_free_centers_rera']/v['ah_free_sleep_centers_rera'],
                   'predicted_positive_fraction_off_rera':v['event_positive_ah_free_centers_other']/v['ah_free_sleep_centers_other']}
    out=dict(rule='Any strictly positive temporal overlap with native arousal_rera. Pooled descriptive centers and distinct model cluster proportions in QC-valid manually asleep centers without source apnea/hypopnea overlap; neither a causal attribution nor an untreated diagnostic AHI.',groups=groups)
    (HERE/'rera_aggregate.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(out),flush=True)


if __name__=='__main__':main()

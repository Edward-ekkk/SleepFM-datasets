"""Same-night frozen AHI ablations and within/whole-record reference comparisons."""
from collections import Counter
from pathlib import Path
import json
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from diagnostics import STEPS, diagnose_scores, distribution, grade, metrics, summarize


MODES=('Pressure','Thermistor')


def scores(path):
    with np.load(path,allow_pickle=False) as z:
        starts,rp,sp,ts,ks,ms,on,ends,tst=(z[k] for k in ('starts','resp','sleep','duration','known_s','manual_s','onsets','ends','ref_tst'))
        row=diagnose_scores(starts,rp,sp,float(ts),ks,ms,on,float(tst))
        expected=int(z['auto_grade'])
        assert (row['auto_all_grade'] if row['auto_all_grade'] is not None else -1)==expected
        assert row['auto_count']==int(z['auto_count']) and row['auto_sleep_s']==float(z['auto_tst'])
        row['fixed']=bool(z['fixed'])
        full_known=ks>=10-1e-6
        interval=np.column_stack((starts+40,starts+50))[full_known]
        center=(on+ends)/2
        row['events_midpoint_observed']=int(np.diff(np.searchsorted(np.sort(center),interval),axis=1).sum())
        row['reference_median_anchor_ahi']=row['events_midpoint_observed']*3600/row['manual_sleep_s'] if row['manual_sleep_s']>0 else None
        exact=row['exact_sleep_observed_s']
        row['manual_exact_tst']=row['manual_count']*3600/exact if exact>0 else None
        row['denom_exact_only']=row['auto_known_count']*3600/exact if exact>0 else None
        row['tst_rounding_seconds']=row['manual_sleep_s']-exact
        intervals=np.column_stack((starts+40,starts+50))
        # Independently verify the coverage counts using disjoint half-open centers.
        if len(intervals):
            p=np.searchsorted(intervals[full_known,0],on,side='right')-1
            if np.any(full_known):
                valid=(p>=0)&(on<intervals[full_known,1][np.maximum(p,0)])
                assert valid.sum()==row['events_observed']
        return row


def summary(rows):
    res=summarize(rows)
    common=[r for r in rows if all(r[s] is not None for s in STEPS)]
    for key in ('denom_exact_only','manual_exact_tst','reference_median_anchor_ahi'):
        res['full_roster'][key]=metrics(rows,key)
        res['common'][key]=metrics(common,key)
    res['additional']={
        'manual_tst_bin_minus_exact_seconds':distribution([r['tst_rounding_seconds'] for r in rows]),
        'events_outside_common_known_input':sum(r['full_events']-r['events_observed'] for r in rows),
        'total_staged_sleep_hours':sum(r['full_sleep_s'] for r in rows)/3600,
        'exact_staged_sleep_hours_observable':sum(r['exact_sleep_observed_s'] for r in rows)/3600,
        'relative_sleep_error_common':distribution([(r['auto_known_sleep_s']-r['manual_sleep_s'])/r['manual_sleep_s'] for r in common]),
        'observable_manual_count_midpoint':sum(r['events_midpoint_observed'] for r in common),
        'source_full_vs_observable_severity_changed_common':sum(r['reference_grade']!=grade(r['oracle_observed']) for r in common),
        'manual_vs_auto_direct_corrected_common':sum(grade(r['auto_all'])!=r['reference_grade']==grade(r['manual']) for r in common),
        'manual_vs_auto_direct_worsened_common':sum(grade(r['manual'])!=r['reference_grade']==grade(r['auto_all']) for r in common),
        'manual_gate_failure':Counter('+'.join(r['manual_failure']) for r in rows if r['manual_failure']),
        'source_severity_counts':dict(Counter(r['reference_grade'] for r in rows)),
        'manual_assisted_minus_full_events_per_night':distribution([r['manual_count']-r['full_events'] for r in common]),
        'observed_hours_distribution':distribution([r['qc_observed_s']/3600 for r in rows]),
        'mean_absolute_whole_to_observed_AHI':distribution([abs(r['oracle_observed']-r['reference']) for r in common]),
    }
    return res


def run(group, expected, nfixed):
    root=HERE/('private_'+group)
    data={}
    for m in MODES:
        for f in root.glob('*_'+m+'.npz'):
            rid=f.name[:-len('_'+m+'.npz')]
            data.setdefault(rid,{})[m]=scores(f)
    assert len(data)==expected and all(set(d)==set(MODES) for d in data.values())
    fixed=[v for v in data.values() if v['Pressure']['fixed']]
    assert len(fixed)==nfixed
    for d in data.values():
        assert d['Pressure']['fixed']==d['Thermistor']['fixed']
        assert d['Pressure']['source_full']==d['Thermistor']['source_full']
    matched=[v for v in fixed if all(v[m]['manual'] is not None for m in MODES)]
    rows={'previous_paired_fixed':fixed,'paired_all_readouts_both_sensors':matched}
    rows['both_views_minimum_four_observed_hours_previous_paired']=[v for v in fixed if all(v[m]['qc_observed_s']>=14400 for m in MODES)]
    if group=='v3':rows['all_source_nights']=list(data.values())
    else:rows['descriptive_only_nonindependent_three']=fixed
    out={'input_nights':expected,'previous_frozen_paired_n':len(fixed),'all_manual_and_automatic_both_sensors':len(matched),
         'model_replays_exact':2*expected,'previous_paired_manual_outputs':dict(Counter(''.join('1' if v[m]['manual'] is not None else '0' for m in MODES) for v in fixed)),
         'groups':{k:{m:summary([v[m] for v in records]) for m in MODES} for k,records in rows.items()}}
    compact={}
    for m in MODES:
        buckets={}
        for name,lo,hi in [('under_one_hour',0,3600),('one_to_under_four_hours',3600,14400),('four_hours_or_more',14400,float('inf'))]:
            rec=[v[m] for v in fixed if lo<=v[m]['qc_observed_s']<hi]
            buckets[name]={'n':len(rec),'severe':sum(r['reference_grade']==3 for r in rec)}
            for k in ('auto_all','manual','oracle_observed'):
                count=metrics(rec,k)
                buckets[name][k]={'valid':count['valid'],'correct':count['correct']}
        compact[m]=buckets
    out['within_prior_paired_coverage_strata']=compact
    release=out['groups']['previous_paired_fixed']
    prior=[168,171] if group=='v3' else [3,3]
    assert [release[m]['full_roster']['auto_all']['correct'] for m in MODES]==prior
    private=HERE/(group+'_outputs.private.json')
    private.write_text(json.dumps(data,allow_nan=False),encoding='utf-8')
    dest=HERE/(group+'_results.json')
    dest.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(group,expected,len(fixed),len(matched),flush=True)


if __name__=='__main__':
    for args in [('v3',270,249),('legacy',8,3)]:run(*args)

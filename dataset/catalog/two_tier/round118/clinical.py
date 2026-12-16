"""Reconcile the published Turkish EDF/XML pairs with the cohort description.

No waveform shifts applied. Oxygen checks test only the stated timing anchors.
All numbers on the thermal or generic airflow view stay separate from counts.
"""
from pathlib import Path
import json
from collections import Counter
HERE=Path(__file__).resolve().parent
def load(name):return json.loads((HERE/name).read_bytes())

def reconcile():
    source=load('../round100/paired.json')
    mapping=load('../round101/groups.json')
    decoded=load('../round103/complete.json')
    rows={r['key']:r for g in source['sources']for r in g['records']}
    groups={r['key']:r for r in mapping['rows']}
    assert len(rows)==len(groups)==len(decoded)==source['unique_xml']==33
    assert len(set(r['xml_sha256']for r in rows.values()))==33
    assert mapping['distinct_nonempty_edf_patient_fields']==mapping['distinct_nonempty_edf_start_fields']==33
    assert mapping['count_by_band']['OSA']['ge30']==5
    out=[];summary=Counter();rates={};scores=Counter()
    for pair in decoded:
        first,second=pair['views']
        clock=pair['clock']
        k=first['key']
        assert k==second['key']==clock['key']and first['signal_data_sha256']==clock['signal_sha256']
        row=rows[k]
        n=row['seconds']
        assert n==first['duration_seconds']==second['duration_seconds']
        assert 30*row['epoch_count']-n==row['stage_seconds_minus_signal']==29
        assert row['primary_flow']==first['flow'] and row['alternative_flow']==second['flow']
        assert set(clock['shifts'])=={'0','29','-29','60','-60'}
        assert all(v['compared']==clock['common']for v in clock['shifts'].values())
        exact=clock['shifts']['0']['exact']
        best=max(v['exact']for key,v in clock['shifts'].items()if key!='0')
        assert exact>best
        for delay,r in clock['shifts'].items():scores[delay]+=r['exact']
        label,=row['scorer_input']
        event_total=row['scorer_input'][label]
        assert event_total==sum(row['apnea_hypopnea'].values())
        assert event_total==groups[k]['counts']['all_xml']
        fmatch=label.casefold()==first['flow'].casefold()
        assert fmatch or label.casefold()==second['flow'].casefold()
        channels=[first['flow'],second['flow'],'Thor','Abdo','SpO2']
        freq=[row['channels'][ch]['hz']for ch in channels]
        assert freq in [[32,32,32,32,16],[64,256,128,128,1]]
        assert clock['hz']==freq[-1]
        ident='explicit_thermal' if freq[-1]==1 else 'secondary_sensor_unspecified'
        rates.setdefault(ident,dict(hz=freq,files=0,checked=0,exact=0,within_one=0))
        grp=rates[ident]
        grp['files']+=1;grp['checked']+=clock['common'];grp['exact']+=exact
        grp['within_one']+=clock['shifts']['0']['within_one']
        possible=first['candidate_windows']
        assert possible==(n-1880)//10+1
        nw=first['signal_windows']
        clean=first['minus_oxygen_artifact_windows']
        assert nw==first['provisional_positive']+first['provisional_negative']
        assert nw-clean==first['artifact_overlapping_windows']
        quality=nw*5>=possible*4 and nw>=1440
        sensitivity=clean*5>=possible*4 and clean>=1440
        amb=groups[k]['group']=='OSA'and groups[k]['folder_band']=='ge30'
        summary.update(pairs=1,events=event_total,match_primary=int(fmatch),match_alt_events=event_total*int(not fmatch),
                       zero_lag_best=int(exact>best),nadir_pairs=clock['common'],
                       enough_input_windows=int(nw>=1440),signal_only=int(quality),
                       after_artifact_exclusion=int(sensitivity),signal_in_group_of_five=int(quality and amb),
                       signal_matched_primary=int(quality and fmatch),signal_with_explicit_thermal=int(quality and ident=='explicit_thermal'))
        out.append(dict(key=k,group=groups[k]['group'],group_band=groups[k]['folder_band'],duration_s=n,
                        xml_input=label,refers_to_primary=fmatch,events=event_total,
                        primary=first['flow'],other=second['flow'],sample_rates=freq,
                        primary_input_windows=nw,geometric_windows=possible,primary_without_oxygen_artifacts=clean,
                        signal_only_thresholds=quality,marked_desaturations=clock['common'],exact_zero=exact,
                        best_nonzero=best,strict_admitted=False))
    assert len(set(t['key']for t in out))==33
    return dict(summary=dict(summary),clock_counts=dict(scores),by_equipment=rates,
                channel_order=['primary','other','thorax','abdomen','SpO2'],rows=out)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    result=reconcile()
    assert result==load('clinical.json')
    print(result['summary'])

from collections import defaultdict
from pathlib import Path
from math import floor
import json
import numpy as np

HERE=Path(__file__).resolve().parent
CAT=HERE.parents[1]/'dataset_acquisition_20261129/catalog'


def rows(name):
    return [json.loads(line) for line in (CAT/name).open()]


def build():
    results={}
    events=rows('events_pediatric_psg9.jsonl')
    stages=rows('stages_pediatric_psg9.jsonl')
    for r in rows('records_pediatric_psg9.jsonl'):
        k=r['record_id']
        if r['label_qc']['missing_source_sessions']:
            results[k]={'status':'missing_companion_EDF_session'};continue
        assert r['label_qc']['epoch_indices_unique'] and r['label_qc']['epoch_seconds']==30
        infant=r['primary_stage_scheme'].startswith('native_InfStage')
        field='native_infant_stage' if infant else 'native_stage'
        sleep={'Q','A'} if infant else {'1','2','3','4','R'}
        wake={'IW'} if infant else {'W'}
        s={z['epoch_number']:z[field] for z in stages if z['record_id']==k and z[field]}
        # Use the entire original scored interval from this night, on the XDF's own clock.
        # The final epoch may finish a fraction of a minute after EDF truncation.
        assert len(s)==max(s)-min(s)+1
        unknown={'M','T'} if infant else set()
        assert set(s.values())<=sleep|wake|unknown
        ev=[v for v in events if v['record_id']==k and v['is_apnea_hypopnea']]
        assert all(v['manual'] for v in ev)
        unique={(e['onset_seconds'],e['end_seconds']) for e in ev}
        assert len(unique)==len(ev)
        count_sleep=count_possible=0
        for a,b in unique:
            idx=floor(a/30)+1
            at=s.get(idx)
            if at in sleep:
                count_sleep+=1
            # Include ambiguous epochs and events straddling a sleep boundary as sensitivity.
            if any(s.get(i) in sleep|unknown for i in range(idx,int(np.ceil(b/30))+1)):
                count_possible+=1
        tst=sum(v in sleep for v in s.values())*30
        uncertain=sum(v in unknown for v in s.values())*30
        low=count_sleep*3600/(tst+uncertain)
        high=count_possible*3600/tst
        g=int(np.searchsorted([5,15,30],low,side='right'))
        h=int(np.searchsorted([5,15,30],high,side='right'))
        results[k]={'status':'stable_reconstructed_band' if g==h else 'unstable_reference_band',
                    'lower':low,'upper':high,'grade':g if g==h else None,'native_scheme':r['primary_stage_scheme'],
                    'minimum_sleep_s':tst,'extra_possible_sleep_s':uncertain}
    return results


if __name__=='__main__':
    for k,r in build().items():
        p=json.loads((HERE/'private_predictions'/('pediatric_psg9_'+k+'.json')).read_bytes())
        print(k,r,p['original_grade'])

from collections import Counter,defaultdict
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
DS=HERE.parents[1]/'dataset_acquisition_20261129/SleepFM/dataset'
POS={'obstructive apnea','central apnea','mixed apnea','apnea','hypopnea','central hypopnea','obstructive hypopnea'}
SLEEP={'Sleep stage N1','Sleep stage N2','Sleep stage N3','Sleep stage R'}


def build():
    groups=defaultdict(dict)
    p=DS/'experiment_ready/additional_v1/evidence/psg_exact_intervals.jsonl'
    for line in p.open():
        r=json.loads(line);rid=r['record_id'];ref=r['reference']
        if not (ref.startswith('manual:') or ref=='clinical_context'):
            continue
        spans=[(v['label'],v['start_sample32'],v['end_sample32']) for v in r['rows']]
        unique=set(spans)
        off,= [a for k,a,b in unique if k=='Lights off']
        on,= [a for k,a,b in unique if k=='Lights on']
        stage=np.zeros(max(max(b for k,a,b in unique),on)+1,dtype='i1')
        for k,a,b in unique:
            if k in SLEEP or k=='Sleep stage W':
                val=1 if k in SLEEP else -1
                assert np.all((stage[a:b]==0)|(stage[a:b]==val)),(rid,k)
                stage[a:b]=val
        stage[:off]=0;stage[on:]=0
        tst=float(np.sum(stage==1))/32
        all_ev=[(a,b) for k,a,b in unique if k.lower() in POS]
        distinct=set(all_ev)
        assert len(distinct)==len(all_ev)
        num=len(distinct)
        at_sleep=sum(stage[a]==1 for a,b in distinct)
        touches=sum((stage[a:b]==1).any() for a,b in distinct)
        groups[rid][ref]={'as_scored':num*3600/tst,'sleep_onset':at_sleep*3600/tst,'touch_sleep':touches*3600/tst,'events':num,'tst_seconds':tst,
                          'original_duplicate_event_rows_removed':sum(k.lower() in POS for k,_,_ in spans)-num}
    assert len(groups)==10
    return groups


if __name__=='__main__':
    refs=build()
    for rid,rs in refs.items():
        assert len({r['tst_seconds'] for r in rs.values()})==1
        p=json.loads((HERE/'private_predictions'/('PSG_IPA_'+rid+'.json')).read_bytes())
        print(rid,'nrefs',len(rs),'pred',p['original_grade'],'tst',round(next(iter(rs.values()))['tst_seconds']/3600,3),'AHI',
              {k:float(np.median([x[k] for x in rs.values()])) for k in ['as_scored','sleep_onset','touch_sleep']},
              'grades',dict(Counter(int(np.searchsorted([5,15,30],x['as_scored'],side='right')) for x in rs.values())))

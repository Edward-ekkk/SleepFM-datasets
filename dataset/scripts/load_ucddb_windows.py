"""Read the separate legacy-UCD pilot with an explicit record and source masks."""
import json
from pathlib import Path
import numpy as np
from load_isleeps_windows import anchor_target

ROOT=Path(__file__).resolve().parents[1]

def load_window(record_id,index=0,*,mode='supervised',root=ROOT):
    rows=[json.loads(s) for s in (Path(root)/'catalog/prepared_UCDDB.jsonl').read_text(encoding='utf-8').splitlines()]
    row=next((r for r in rows if r['record_id']==record_id),None)
    if row is None or not row['experiment_ready_for_current_four_channel_pilot']:raise ValueError('Record not admitted')
    with np.load(Path(root)/row['derived_path'],allow_pickle=False) as z:
        valid=z['signal_valid_1s'];duration=len(valid)
        if mode=='supervised':starts=z['window_start_seconds']
        elif mode=='inference':
            # Inference coverage must never be selected using true labels.
            starts=np.arange(900,max(900,duration-900-79),10,dtype=np.int32)
            pref=np.r_[0,np.cumsum(valid)]
            starts=starts[(pref[starts+80]-pref[starts])==80]
        else:raise ValueError('mode must be supervised or inference')
        start=int(starts[index]);target=slice(start+40,start+50)
        assert valid[start:start+80].all()
        event=z['y_event'][target].astype(np.int64);sleep=z['y_sleep'][target].astype(np.int64)
        out={'x':z['x'][:,start*32:(start+80)*32].copy(),'event':event,'sleep':sleep,
             'anchor':anchor_target(event),'record_id':record_id,'person_id':'UCDDB:'+record_id,
             'window_start_seconds':start,'available_windows':len(starts),'mode':mode,
             'protocol':'legacy_native_labels_clock_assumption_explicit; not frozen_AHI3A'}
        for name,positions in [('onset',z['event_onset_seconds']),('offset',z['event_onset_seconds']+z['event_duration_seconds'])]:
            positions=np.floor(positions).astype(np.int64)
            values=np.isin(np.arange(start+40,start+50),positions).astype(np.int64)
            values[(event<0)|(sleep<0)]=-1;out[name]=values
        assert out['x'].shape==(4,2560) and np.isfinite(out['x']).all()
        return out

if __name__=='__main__':
    rows=[json.loads(s) for s in (ROOT/'catalog/prepared_UCDDB.jsonl').read_text(encoding='utf-8').splitlines()]
    counts={};tested=0
    for row in rows:
        rid=row['record_id'];counts[rid]={}
        for mode in ['supervised','inference']:
            item=load_window(rid,mode=mode);counts[rid][mode]=item['available_windows']
            for i in sorted({0,item['available_windows']//2,item['available_windows']-1}):
                value=load_window(rid,i,mode=mode)
                assert all(value[k].shape==(10,) for k in ['event','sleep','onset','offset'])
                tested+=1
    result={'records':len(counts),'loaded_boundary_middle_last_windows':tested,
            'supervised_windows':sum(v['supervised'] for v in counts.values()),
            'signal_only_inference_windows':sum(v['inference'] for v in counts.values()),'all_checks_passed':True}
    (ROOT/'qc/UCDDB_loader_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))

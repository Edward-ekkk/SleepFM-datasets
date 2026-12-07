"""Read author-released band/interval series with their own clocks and task labels."""
import csv,collections
import numpy as np


def read_rsa_series(path,kind='resp'):
    if kind not in ('resp','rr'):raise ValueError('kind must be resp or rr')
    expected=['participant_id','session_id','resp_amplitude' if kind=='resp' else 'rr','timestamps','protocol_step','output'];groups=collections.defaultdict(list)
    with open(path,encoding='utf-8-sig',newline='') as f:
        rows=(line.split() for line in f) if kind=='resp' else csv.reader(f)
        if next(rows)!=expected:raise ValueError('Unverified release column schema')
        for row in rows:
            if len(row)!=6:raise ValueError('Malformed source row')
            groups[(row[0],row[1])].append([float(x) for x in row[2:]])
    result={}
    for key,rows in groups.items():
        a=np.asarray(rows);t=a[:,1];clock=bool(np.all(np.isfinite(t)) and np.all(np.diff(t)>0))
        result[key]={'values':a[:,0],'source_time_seconds':t,'protocol_step':a[:,2],'source_paced_vs_free':a[:,3],'source_units':'mV' if kind=='resp' else 'ms','source_kind':'Sleepsense_band_amplitude' if kind=='resp' else 'RR_intervals_not_raw_ECG','monotonic_clock_verified':clock,'physical_continuity_or_cross_device_sync_verified':False,'apnea_event_truth':None,'timebase_training_ready':False}
    return result

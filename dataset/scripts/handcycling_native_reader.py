"""Read measured respiratory/oximetry clocks without interpolating stored gaps."""
import h5py
import numpy as np


def read_handcycling_native(path):
    signals={}
    with h5py.File(path,'r') as f:
        expected={'ACCELEROMETER_3D','ECG_LEAD_OFF_8_CH','ELECTROCARDIOGRAM_8_CH','RESPIRATION_3_CH','SPO2','TEMPERATURE'}
        if set(f.keys())!=expected:raise ValueError('Source groups changed; review extra or missing modalities before reuse')
        for family,names in [('RESPIRATION_3_CH',['abd','trx','xif']),
                             ('SPO2',['spo2_eng','spo2_perfusion_eng','spo2_quality_eng','spo2_status_eng'])]:
            if family not in f or len(f[family])!=1:raise ValueError('Unexpected device group; do not choose silently')
            device=next(iter(f[family]));g=f[family][device];t=g['t'][:].reshape(-1)
            if not np.issubdtype(t.dtype,np.integer):raise ValueError('Unexpected timestamp encoding')
            for n in names:
                v=g[n]['vEng'][:].reshape(-1)
                if len(v)!=len(t):raise ValueError('Signal and stored clock lengths differ')
                signals[n]={'values':v,'timestamp_ms':t.copy(),'hdf_path':f'{family}/{device}/{n}/vEng',
                            'relative_seconds':(t-t[0]).astype(float)/1000 if len(t) else np.array([])}
        if 'TEMPERATURE' in f:
            for device,g in f['TEMPERATURE'].items():
                t=g['t'][:].reshape(-1);v=g['0']['vEng'][:].reshape(-1)
                if len(v)!=len(t):raise ValueError('Temperature clock length differs')
                signals['temperature_'+device]={'values':v,'timestamp_ms':t,'hdf_path':f'TEMPERATURE/{device}/0/vEng',
                                               'relative_seconds':(t-t[0]).astype(float)/1000 if len(t) else np.array([])}
    origin=min(int(s['timestamp_ms'][0]) for s in signals.values() if len(s['timestamp_ms']))
    for s in signals.values():s['seconds_from_common_origin']=(s['timestamp_ms']-origin).astype(float)/1000
    return {'signals':signals,'common_origin_timestamp_ms':origin,
            'timestamp_scale_evidence':'Author MATLAB datetime seventh argument is milliseconds; native respiratory 20 ms steps match declared 50 Hz.',
            'interpolation_performed':False,'timezone_shift_applied':False,
            'respiratory_unit_status':'README mV conflicts with metadata PDF and paper RUS; preserve vEng without calibration conversion',
            'oximetry_status_and_quality_are_not_assumed_percentages':True,
            'airflow_present':False,'clinical_event_labels':None,'timebase_training_ready':False}

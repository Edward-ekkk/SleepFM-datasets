"""Read the publisher's sparse CSV header without inventing sample timestamps."""
import csv,datetime
import numpy as np


def read_bcg32_signal(path,kind='resp'):
    if kind not in ('resp','BCG'):raise ValueError('Unknown source modality')
    with open(path,'r',encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f);header=next(reader);first=next(reader)
        if header!=['Resp' if kind=='resp' else 'BCG','Timestamp','fs'] or len(first)!=3:raise ValueError('Unverified published signal schema')
        start_ms=int(first[1]);fs=float(first[2]);values=[float(first[0])]
        if not np.isfinite(fs) or fs<=0:raise ValueError('Invalid published sample rate')
        for row in reader:
            if len(row)==3 and row[1:]==['','']:row=row[:1]
            if len(row)!=1:raise ValueError('Unexpected row metadata or discontinuity marker; do not silently ignore')
            values.append(float(row[0]) if row[0] else float('nan'))
    v=np.asarray(values);t=np.arange(len(v))/fs
    return {'resp_values' if kind=='resp' else 'bcg_values':v,'values':v,'published_sampling_hz':fs,'source_first_timestamp_unix_ms':start_ms,'first_timestamp_UTC':datetime.datetime.fromtimestamp(start_ms/1000,datetime.timezone.utc).isoformat(),'nominal_relative_time_seconds':t,'per_sample_clock_measured':False,'sampling_continuity_independently_verified':False,'signal_sensor':'capacitive chest band per primary paper' if kind=='resp' else 'bed ballistocardiogram per primary paper','source_values_unchanged':True,'apnea_event_truth':None,'timebase_training_ready':False}


def read_bcg32_resp(path):
    return read_bcg32_signal(path,'resp')

"""Preserve native pressure clocks and split author-padded multimodal tables safely."""
import csv
import re
from pathlib import Path
import numpy as np

PROCESSED_COLUMNS = [
    'PSD Time [s]', 'PSD Gauge Pressure [cmH2O]',
    'PSD Inspiratory Differential Pressure [cmH2O]', 'PSD Expiratory Differential Pressure [cmH2O]',
    'PSD Flow [L/s]', 'PSD Tidal Volume [L]', 'PSD Inspiratory Indicies',
    'EIT Time [s]', 'EIT Global Aeration', 'ECG Time [s]', 'ECG [mV]',
    'PPG Time [s]', 'PPG0', 'PPG1', 'PPG2', 'HRB Time [s]',
    'HRB Heartrate [bpm]', 'HRB RR Interval [ms]',
]
GROUPS = {'pressure_flow': (0,6), 'global_aeration': (7,9),
          'ecg': (9,11), 'ppg': (11,15), 'heart_rate_belt': (15,18)}


def read_pressure(path):
    path=Path(path)
    with path.open(newline='',encoding='utf-8-sig') as stream:
        reader=csv.reader(stream);headers=next(reader);metadata=[]
        if len(headers)!=5 or headers[0]!='Time [s]' or headers[-1]!='StartTime':
            raise ValueError('Unknown native pressure schema')
        for i,row in enumerate(reader,1):
            if len(row)!=5:raise ValueError('Inconsistent pressure row width')
            if row[4]:metadata.append({'source_data_row_1based':i,'start_time_literal':row[4]})
    numeric=np.loadtxt(path,delimiter=',',skiprows=1,usecols=(0,1,2,3),ndmin=2)
    raw=path.name.endswith('_raw.csv')
    allocated_pressure=0.0 if raw else -1.25*70.306957829636
    allocated=(numeric[:,0]<0)&np.all(np.isclose(numeric[:,1:4],allocated_pressure,rtol=0,atol=1e-11),axis=1)
    kept=np.flatnonzero(~allocated);count=int(kept[-1]+1) if kept.size else 0
    if count<len(numeric) and not np.all(allocated[count:]):raise ValueError('Invalid allocation suffix')
    return {'source_columns':headers,'source_numeric':numeric,'time_seconds':numeric[:,0],
            'pressure_values':numeric[:,1:4],'source_metadata':metadata,
            'values_are_ADC_counts':raw,'acquired_rows':count,
            'trailing_preallocation_rows':len(numeric)-count,
            'acquired_time_seconds':numeric[:count,0],'acquired_pressure_values':numeric[:count,1:4],
            'preallocation_retained_in_source_numeric':True,
            'timestamps_not_replaced_by_nominal_100Hz':True,'absolute_datetime_established':False}


def read_processed(path):
    path=Path(path)
    with path.open(newline='',encoding='utf-8-sig') as stream:headers=next(csv.reader(stream))
    if headers not in [PROCESSED_COLUMNS,PROCESSED_COLUMNS[:15]]:
        raise ValueError('Unknown processed-column layout')
    matrix=np.loadtxt(path,delimiter=',',skiprows=1,ndmin=2)
    if matrix.shape[1]!=len(headers):raise ValueError('Column count mismatch')
    groups={}
    for name,(start,end) in GROUPS.items():
        if start>=matrix.shape[1]:continue
        full=matrix[:,start:end];nonzero=np.flatnonzero(np.any(full!=0,axis=1))
        count=int(nonzero[-1]+1) if nonzero.size else 0
        # Author allocates zeros then writes each modality at its own length.
        # Preserve the original matrix and flag suffix rows, never erase interior zeros.
        groups[name]={'source_columns':headers[start:end],'time_seconds':full[:count,0],
                      'values':full[:count,1:],'source_rows':count,
                      'trailing_layout_padding_rows':int(len(matrix)-count),
                      'clock_alignment_independently_verified':False}
    indices=matrix[:,6];nonzero=np.flatnonzero(indices!=0)
    count=int(nonzero[-1]+1) if nonzero.size else 0
    belt=groups.get('heart_rate_belt')
    rr_is_index=None if belt is None else bool(
        len(belt['values'])>1 and np.all(belt['values'][:,-1]==np.rint(belt['values'][:,-1]))
        and np.all(np.diff(belt['values'][:,-1])==1))
    return {'source_matrix':matrix,'source_columns':headers,'modalities':groups,
            'inspiratory_indices_source':indices[:count],
            'inspiratory_indices_are_algorithmic_not_clinical_events':True,
            'author_padding_retained_in_source_matrix':True,
            'heart_rate_belt_RR_column_matches_author_row_index_bug':rr_is_index,
            'clinical_event_labels':None,'timebase_training_ready':False,
            'reader_resampling_or_clock_repair_performed':False}


def read_raw_device(path):
    path=Path(path);times=[]
    with path.open(newline='',encoding='utf-8-sig') as stream:
        reader=csv.reader(stream);headers=next(reader)
        if headers not in [['Time','ECG [mV]'],['Time','PPG0','PPG1','PPG2'],['Time','msgid','rr_ms','hr_bpm']]:
            raise ValueError('Unknown device stream schema')
        for row in reader:
            if len(row)!=len(headers) or not re.fullmatch(r'\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?',row[0]):
                raise ValueError('Invalid device time or row width')
            times.append(row[0])
    seconds=np.asarray([int(s[:2])*3600+int(s[3:5])*60+float(s[6:].rstrip('Z')) for s in times])
    values=np.loadtxt(path,delimiter=',',skiprows=1,usecols=tuple(range(1,len(headers))),ndmin=2)
    return {'source_columns':headers,'source_time_text':times,'source_time_of_day_seconds':seconds,
            'values':values,'date_timezone_and_12h_offset_not_inferred':True,
            'automatic_clock_unwrap_or_shift_performed':False}

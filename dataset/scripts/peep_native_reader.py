"""Read native PEEP arrays; preserve source clocks, author padding and derived labels."""
import csv
from pathlib import Path
import numpy as np

RAW_COLUMNS=['Time [s]','Gauge Pressure','Inspiratory differenrtial pressure',
             'Expiratory differenrtial pressure','Chest circumference','Abdominal circumference',
             'Chest crossectional depth [mm]','Chest crossectional width [mm]']
UNIT_COLUMNS=['Time [s]','Gauge Pressure [cmH2O]','Inspiratory differenrtial pressure [cmH2O]',
              'Expiratory differenrtial pressure [cmH2O]','Chest circumference [mm]',
              'Abdominal circumference [mm]','Chest crossectional depth [mm]','Chest crossectional width [mm]']
PROCESSED_COLUMNS=['Time [s]','Pressure [cmH2O]','Flow [L/s]','V_tidal [L]','Chest [mm]',
                   'Abd [mm]','Inspiratory Indicies','Time (Aeration Data)_[s]',
                   'Global Aeration','Inspiratory Indicies (Aeration Data)']


def read_native(path):
    path=Path(path)
    with path.open(newline='',encoding='utf-8-sig') as stream:headers=next(csv.reader(stream))
    raw=path.name.endswith('_raw.csv')
    if headers!=(RAW_COLUMNS if raw else UNIT_COLUMNS):raise ValueError('Unknown native PEEP schema')
    matrix=np.loadtxt(path,delimiter=',',skiprows=1,ndmin=2)
    if matrix.shape[1]!=8:raise ValueError('Invalid column count')
    negative=np.flatnonzero(matrix[:,0]<0);n=int(negative[0]) if negative.size else len(matrix)
    if raw and n<len(matrix) and not np.all(matrix[n:,1:]==0):
        raise ValueError('Negative-clock region contains unexpected acquired values')
    if n<len(matrix) and not np.all(matrix[n:,0]==matrix[n,0]):
        raise ValueError('Unexpected negative-clock suffix')
    return {'source_matrix':matrix,'source_columns':headers,'acquired_matrix':matrix[:n],
            'acquired_time_seconds':matrix[:n,0],'trailing_preallocated_rows':len(matrix)-n,
            'raw_ADC_and_encoder_counts':raw,'clock_not_replaced_by_nominal100Hz':True,
            'chest_depth_width_header_mm_conflicts_with_author_code_cm':True,
            'preallocation_retained_in_source_matrix':True,'clinical_event_labels':None,
            'timebase_training_ready':False}


def read_processed(path):
    path=Path(path)
    with path.open(newline='',encoding='utf-8-sig') as stream:headers=next(csv.reader(stream))
    if headers!=PROCESSED_COLUMNS:raise ValueError('Unknown processed PEEP schema')
    matrix=np.loadtxt(path,delimiter=',',skiprows=1,ndmin=2)
    if matrix.shape[1]!=10:raise ValueError('Invalid column count')
    eit=matrix[:,7:9];rows=np.flatnonzero(np.any(eit!=0,axis=1));n=int(rows[-1]+1) if rows.size else 0
    annotations={}
    for k,col in [('pressure_flow_inspiratory_indices',6),('EIT_inspiratory_indices',9)]:
        v=matrix[:,col];nz=np.flatnonzero(v!=0);count=int(nz[-1]+1) if nz.size else 0
        annotations[k]=v[:count]
    return {'source_matrix':matrix,'source_columns':headers,
            'pressure_flow_chest_abdomen':{'time_seconds':matrix[:,0],'values':matrix[:,1:6]},
            'EIT_global_aeration':{'time_seconds':eit[:n,0],'values':eit[:n,1],
                                  'trailing_layout_padding_rows':len(matrix)-n},
            'algorithmic_inspiratory_indices':annotations,'author_rebuilt_uniform100Hz_clock':True,
            'not_independent_raw_clock_validation':True,'clinical_event_labels':None,
            'timebase_training_ready':False,'reader_resampling_or_clock_repair_performed':False}

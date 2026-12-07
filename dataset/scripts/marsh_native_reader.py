"""Read released MARSH arrays without assuming that annotations share a channel clock."""
import re
from pathlib import Path
import numpy as np
from scipy.io import loadmat


def read_marsh_native(root,record_id):
    if not re.fullmatch(r'\d{4}',str(record_id)):raise ValueError('Expected original four-digit source ID')
    folder=Path(root)/str(record_id);signals={};marks={}
    for name in ['ECG','IP','NASAL','PPG','ECG_annot','IP_annot','NASAL_annot']:
        obj=loadmat(folder/(name+'.mat'),simplify_cells=True)
        keys=[k for k in obj if not k.startswith('__')]
        if keys!=[name]:raise ValueError(f'Unexpected MATLAB fields: {name} {keys}')
        a=np.asarray(obj[name])
        if a.ndim!=1 or not np.issubdtype(a.dtype,np.number):raise ValueError('Expected numeric vector')
        if name.endswith('_annot'):marks[name]=a
        else:signals[name]=a
    return {'signals':signals,'source_peak_positions':marks,'sampling_hz_stored_in_mat':None,'paper_reported_sampling_hz':{'IP':250,'PPG':500,'ECG':None,'NASAL':None},'time_seconds':None,'annotation_time_seconds':None,'annotation_index_origin':None,'annotation_clock_status':'HOLD_UNDOCUMENTED_PER_RECORD_CLOCK_AND_RANGE_ANOMALIES','physical_calibration':'not supplied per channel in released MAT','apnea_event_truth':None,'timebase_training_ready':False}

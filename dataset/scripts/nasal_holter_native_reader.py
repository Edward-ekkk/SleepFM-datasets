"""Keep both nasal pressure columns, source polarity and author nominal sampling."""
import numpy as np
from scipy.io import loadmat


def read_nasal_holter(path):
    data=loadmat(path,simplify_cells=True)
    if set(k for k in data if not k.startswith('__'))!={'fieldValue'}:raise ValueError('Unexpected MAT variable schema')
    v=np.asarray(data['fieldValue'])
    if v.ndim!=2 or v.shape[1]!=2 or not np.issubdtype(v.dtype,np.number):raise ValueError('Expected two numeric nasal columns')
    return {'source_columns':v,'column_names':['nasal_column_1','nasal_column_2'],'anatomical_left_right_order_verified':False,'author_nominal_sampling_hz':6.0,'nominal_relative_seconds':np.arange(len(v))/6,'measured_sample_timestamps':None,'absolute_start_time':None,'author_combined_flow_rule':'column_1 minus column_2; not applied to native data','source_polarity_preserved':True,'apnea_event_truth':None,'PSG_sleep_stage_truth':None,'artifact_ground_truth':None,'timebase_training_ready':False}

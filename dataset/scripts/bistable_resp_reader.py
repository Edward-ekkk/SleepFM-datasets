"""Preserve processed thermistor trials and their derived cycle/phase variables."""
from scipy.io import loadmat
import numpy as np


def read_bistable_resp(path):
    data=loadmat(path,simplify_cells=True)
    if set(k for k in data if not k.startswith('__'))!={'test_Resp'}:raise ValueError('Unexpected MAT variables')
    output={}
    for row in data['test_Resp']:
        rid=int(row['SubjectID']);a=np.asarray(row['All_resp_button']);names=[str(n) for n in row['All_resp_button_Varnames']]
        if rid in output or names!=['RespSignal','RespCycle','RespPhase'] or a.ndim!=3 or a.shape[1:]!=(3,801):raise ValueError('Unexpected source schema')
        if row['All_button_type'].shape!=(a.shape[0],7):raise ValueError('Behavioral labels and epochs disagree')
        blocks=list(row['Resp']['RespDispOn'])
        if not all(b.ndim==3 and b.shape==(6,3,7801) for b in blocks):raise ValueError('Unexpected display-trial dimensions')
        output[rid]={'source_fields':row,'respiratory_variables':names,'processed_button_epochs':a,'relative_button_time_seconds':np.arange(-400,401)/100,'processed_rate_hz':100,'display_trial_blocks':blocks,'display_trial_time_origin':None,'absolute_acquisition_time':None,'original_raw_signal':None,'apnea_event_truth':None,'timebase_training_ready':False}
    return output

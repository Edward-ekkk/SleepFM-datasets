"""Read human native excerpts and the separately released resampled rat example."""
import io,re,zipfile
import numpy as np


def read_rsa_toolbox(archive,record_id,species='human'):
    if species not in ('human','rat'):raise ValueError('Species must be explicit')
    pattern=r'S\d{2}' if species=='human' else r'R\d{2}'
    if not re.fullmatch(pattern,record_id):raise ValueError('Unexpected original record ID')
    with zipfile.ZipFile(archive) as z:
        raw=z.read(f'{species}/{record_id}.txt')  # Complete member read also checks CRC.
    a=np.loadtxt(io.BytesIO(raw),delimiter='\t',ndmin=2)
    if a.shape[1]!=2:raise ValueError('Expected ECG then respiration only')
    fs=1000 if species=='human' else 500
    return {'ECG':a[:,0],'RESP':a[:,1],'published_sampling_hz':fs,'relative_nominal_seconds':np.arange(len(a))/fs,'actual_acquisition_timestamps':None,'species':species,'respiration_is_resampled_by_author':species=='rat','respiration_hardware_rate_hz':1000 if species=='human' else 200,'physical_units':'not established by per-file headers','apnea_event_truth':None,'timebase_training_ready':False}

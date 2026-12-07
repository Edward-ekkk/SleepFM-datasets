"""Read released pediatric PPG/airflow segments; mixed artifact labels are not apnea truth."""
import numpy as np
from scipy.io import loadmat

def parse_sleep43_record(raw):
    ppg=raw['PPG'];airflow=raw['Airflow'];signals={k:np.asarray(x['v']).reshape(-1) for k,x in [('PPG',ppg),('Airflow',airflow)]}
    hz={'PPG':float(ppg['fs']),'Airflow':float(airflow['fs'])}
    if any(v<=0 or not np.isfinite(v) for v in hz.values()):raise ValueError('Invalid published sample rate')
    if len({len(v)/hz[k] for k,v in signals.items()})!=1:raise ValueError('Unverified signal-duration alignment')
    quality=np.asarray(ppg['SQI']['v']).reshape(-1);artifact=np.asarray(airflow['artifact']['v']).reshape(-1);rr=np.asarray(airflow['rr']['v']).reshape(-1)
    if len(quality)!=len(signals['PPG']) or float(ppg['SQI']['fs'])!=hz['PPG']:raise ValueError('Source SQI extent/rate mismatch')
    if len(artifact)!=len(signals['Airflow']) or len(rr)!=len(artifact) or float(airflow['rr']['fs'])!=hz['Airflow']:raise ValueError('Source airflow auxiliary extent/rate mismatch')
    return {'record_name':str(raw['name']),'signals':signals,'sampling_hz':hz,'relative_sample_times':{k:np.arange(len(v))/hz[k] for k,v in signals.items()},'airflow_sensor_as_published':str(airflow['method']),'ppg_source_SQI':quality,'airflow_mixed_artifact_mask':artifact,'source_respiration_rate_series':rr,'source_window_respiration_rates':np.asarray(airflow['winRR']).reshape(-1),'window_rate_time_axis':None,'sleep_stage_truth':None,'apnea_event_truth':None,'artifact_mask_is_not_pure_acquisition_failure':True,'timebase_training_ready':False}

def read_sleep_ppg43(path,record_name):
    rows=loadmat(path,simplify_cells=True)['sleepData'];matches=[r for r in rows if str(r['name'])==record_name]
    if len(matches)!=1:raise ValueError('Missing or ambiguous original segment name')
    return parse_sleep43_record(matches[0])

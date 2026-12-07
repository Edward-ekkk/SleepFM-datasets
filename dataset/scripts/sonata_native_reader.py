"""Read the author's published CSV without pretending that 500 Hz is native hardware rate."""
from pathlib import Path
import numpy as np


def read_sonata_csv(path):
    p=Path(path);a=np.loadtxt(p,delimiter=',',ndmin=2)
    if a.shape[1]!=2:raise ValueError('Expected published time/value columns')
    device=p.parent.name
    if device not in ['Medicom','Empatica','Maxim','Polar']:raise ValueError('Unknown source device')
    hardware={'Medicom':250,'Empatica':64,'Maxim':256,'Polar':55}[device]
    return {'published_time_seconds':a[:,0],'published_values':a[:,1],'source_device':device,'hardware_sampling_hz':hardware,'published_resampled_hz':500,'author_preprocessed':True,'author_interpolation':'PCHIP to common 500 Hz','native_hardware_samples':None,'clinical_apnea_events':None,'quality_fault_truth':None,'timebase_training_ready':False}

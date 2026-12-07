"""Decode Fantasia WFDB 16/212 originals and verify every channel checksum."""
from pathlib import Path
import numpy as np


def read_fantasia_native(stem):
    stem=Path(stem);lines=[l.split() for l in stem.with_suffix('.hea').read_text('ascii').splitlines() if l.strip() and not l.startswith('#')]
    h=lines[0];count=int(h[1]);fs=float(h[2]);n=int(h[3]);channels=lines[1:]
    if len(channels)!=count or len({c[0] for c in channels})!=1 or len({c[1] for c in channels})!=1:raise ValueError('Unsupported WFDB layout')
    file=(stem.parent/channels[0][0]).resolve();file.relative_to(stem.parent.resolve());fmt=channels[0][1];raw=file.read_bytes()
    if fmt=='16':
        if len(raw)!=n*count*2:raise ValueError('Incomplete 16-bit waveform')
        digital=np.frombuffer(raw,dtype='<i2').reshape(n,count).copy();missing=-32768
    elif fmt=='212':
        samples=n*count
        if len(raw)!=((samples+1)//2)*3:raise ValueError('Incomplete packed waveform')
        b=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int16)
        a=np.empty(len(b)*2,dtype=np.int16);a[0::2]=b[:,0]|((b[:,1]&15)<<8);a[1::2]=b[:,2]|((b[:,1]&240)<<4);a[a>=2048]-=4096
        digital=a[:samples].reshape(n,count);missing=-2048
    else:raise ValueError('Only the verified 16/212 formats are supported')
    names=[];physical=np.empty_like(digital,dtype=float);checks=[]
    for i,c in enumerate(channels):
        if len(c)!=9:raise ValueError('Unexpected source header columns')
        gain=float(c[2]);baseline=int(c[4]);initial=int(c[5]);expected=int(c[6])&65535
        if not np.isfinite(gain) or gain<=0:raise ValueError('Invalid calibration gain')
        actual=int(digital[:,i].sum(dtype=np.int64))&65535
        if actual!=expected or int(digital[0,i])!=initial:raise ValueError('Channel checksum or initial sample mismatch')
        physical[:,i]=(digital[:,i]-float(baseline))/gain;physical[digital[:,i]==missing,i]=np.nan;names.append(c[-1]);checks.append({'signal':c[-1],'checksum_mod65536':actual,'checksum_pass':True,'initial_sample_pass':True,'missing_sentinel_samples':int(np.sum(digital[:,i]==missing))})
    return {'digital':digital,'signals':physical,'signal_names':names,'sampling_hz':fs,'record_duration_seconds':n/fs,'wfdb_format':fmt,'channel_checks':checks,'units_explicit_in_header':False,'physical_units_certified':False,'respiration_sensor_subtype':None,'apnea_event_truth':None,'timebase_training_ready':False}

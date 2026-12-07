"""Read native BH3 and E4 streams without pretending their device clocks are aligned."""
import csv,io,zipfile
from pathlib import Path
import numpy as np


def read_bh3_waveform(zip_path, channel='RESP'):
    suffix,expected={'RESP':('_Breathing.csv',25), 'ECG':('_ECG.csv',250)}[channel]
    with zipfile.ZipFile(zip_path) as z:
        candidates=[n for n in z.namelist() if n.endswith(suffix)]
        if len(candidates)!=1:raise ValueError('Expected one source waveform')
        name=candidates[0]
        with io.TextIOWrapper(z.open(name),encoding='utf-8-sig',newline='') as f:
            rows=csv.reader(f); header=next(rows);times=[];values=[]
            for row in rows:
                if len(row)!=2:raise ValueError('Unexpected waveform columns')
                # Source BH3 date is day/month/year, confirmed by SessionInfo.txt.
                t=row[0];times.append(t[6:10]+'-'+t[3:5]+'-'+t[:2]+'T'+t[11:]);values.append(float(row[1]))
    ticks=np.asarray(times,dtype='datetime64[ms]');raw=np.asarray(values,dtype=float)
    invalid=(raw==0)|(raw==16777216) if channel=='RESP' else ~np.isfinite(raw)
    physical=(raw-2048)*0.00625 if channel=='ECG' else raw.copy()
    physical[invalid]=np.nan
    return {'member':name,'columns':header,'source_values':raw,'values':physical,
            'source_clock_without_timezone':ticks,'relative_seconds':(ticks-ticks[0])/np.timedelta64(1,'s'),
            'nominal_sampling_hz':expected,'units':'mV' if channel=='ECG' else 'uncalibrated ADC bits',
            'source_declared_invalid_mask':invalid,'timezone_certified':False,'clinical_event_labels':None}


def read_e4_bvp(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        with io.TextIOWrapper(z.open('BVP.csv'),encoding='utf8') as f:
            start=float(next(f));fs=float(next(f));values=np.loadtxt(f,dtype=float)
    if fs<=0 or not np.isfinite(start):raise ValueError('Invalid E4 header')
    return {'source_utc_start_seconds':start,'sampling_hz':fs,'values':values,
            'relative_nominal_seconds':np.arange(len(values))/fs,
            'per_sample_acquisition_timestamps_available':False,
            'clinical_event_labels':None,'units':'source BVP units, not SpO2'}

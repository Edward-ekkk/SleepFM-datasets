"""Read original WESAD text and E4 ZIPs without deserializing author pickle files."""
import csv, io, json, re, zipfile
from decimal import Decimal
from pathlib import Path
import numpy as np


def read_wesad_respiration(path):
    with Path(path).open(encoding='utf-8-sig') as handle:
        header=None
        for line in handle:
            if line.startswith('# {'): header=json.loads(line[2:])
            if 'EndOfHeader' in line: break
        else: raise ValueError('No complete native header')
    if header is None or len(header)!=1: raise ValueError('Unexpected device header')
    device=next(iter(header.values()));sensors=device['sensor'];columns=device['column']
    if len(sensors)!=8 or columns[:2]!=['nSeq','DI'] or len(columns)!=10:
        raise ValueError('Unexpected native column layout')
    if sensors.count('RESPIRATION')!=1: raise ValueError('Need exactly one measured respiration sensor')
    position=sensors.index('RESPIRATION')
    data=np.loadtxt(path,comments='#',usecols=[0,1,position+2],dtype=np.int64,ndmin=2)
    values=data[:,2];fs=float(device['sampling rate']);bits=int(device['resolution'][position])
    if fs<=0 or bits!=16: raise ValueError('Unexpected sampling rate or ADC resolution')
    return {'sequence':data[:,0],'digital_input':data[:,1],'respiration_adc':values,
            'respiration_relative_percent':(values/2**bits-0.5)*100,
            'nominal_relative_seconds':np.arange(len(values))/fs,'nominal_sampling_hz':fs,
            'recording_date_and_time_as_declared':device['date']+' '+device['time'],
            'absolute_timezone_established':False,'measured_per_sample_timestamps_available':False,
            'header_sensor_names':sensors,'ADC_bits':bits,
            'calibration_evidence':'Author README II.1: (signal/2^16 - 0.5)*100; relative respiration percent, not SpO2.',
            'clinical_event_labels':None,'timebase_training_ready':False}


def read_wesad_e4(path):
    result={}
    with zipfile.ZipFile(path) as z:
        bad=z.testzip()
        if bad: raise ValueError('Nested E4 ZIP CRC failure: '+bad)
        for name,expected_fs,ncols in [('BVP.csv',64,1),('ACC.csv',32,3),('EDA.csv',4,1),('TEMP.csv',4,1)]:
            matches=[x for x in z.namelist() if x.rsplit('/',1)[-1]==name]
            if len(matches)!=1:raise ValueError('Missing or ambiguous E4 original: '+name)
            with z.open(matches[0]) as raw:
                data=np.loadtxt(io.TextIOWrapper(raw,encoding='utf-8-sig'),delimiter=',',ndmin=2)
            if data.shape[1]!=ncols or data.shape[0]<3:raise ValueError('Unexpected E4 shape')
            origin=data[0];rates=data[1]
            if not np.all(origin==origin[0]) or not np.all(rates==expected_fs):raise ValueError('Unexpected E4 clocks')
            result[name[:-4]]={'values':data[2:],'start_unix_seconds':float(origin[0]),'sampling_hz':expected_fs,
                              'nominal_relative_seconds':np.arange(len(data)-2)/expected_fs}
    return {'signals':result,'chest_wrist_alignment_verified':False,'SpO2_present':False,
            'derived_HR_IBI_tags_not_clinical_event_labels':True}


def _minutes_seconds(text):
    text=text.strip()
    if not re.fullmatch(r'\d+(?:\.\d{1,2})?',text):raise ValueError('Unexpected minutes.seconds notation')
    value=Decimal(text);minutes=int(value);seconds=(value-minutes)*100
    if seconds!=int(seconds) or not 0<=seconds<60:raise ValueError('Invalid seconds component')
    return minutes*60+int(seconds)


def read_wesad_protocol(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as handle:rows=list(csv.reader(handle,delimiter=';'))
    rows={row[0].strip():row[1:] for row in rows if row and row[0].strip() in ['# ORDER','# START','# END']}
    if set(rows)!={'# ORDER','# START','# END'}:raise ValueError('Missing protocol fields')
    intervals=[]
    for name,start,end in zip(rows['# ORDER'],rows['# START'],rows['# END']):
        if not name.strip():continue
        a,b=_minutes_seconds(start),_minutes_seconds(end)
        if b<=a:raise ValueError('Nonpositive protocol interval')
        intervals.append({'condition':name,'start_seconds_from_chest_recording':a,'end_seconds_from_chest_recording':b,
                          'source_start_text':start,'source_end_text':end,
                          'author_excludes_reading_condition':name in ['bRead','fRead','sRead']})
    return {'intervals':intervals,'clinical_apnea_event_supervision':False,
            'time_notation':'minutes.seconds using two-decimal base-100 seconds, not decimal minutes',
            'aligned_to_chest_by_author_definition':True,'alignment_to_E4_verified':False}

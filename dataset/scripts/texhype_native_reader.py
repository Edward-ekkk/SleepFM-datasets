"""Read original ADC values and button clocks; preserve repeats and startup samples."""
import csv,io,re,zipfile
import numpy as np

STAMP=r'(\d{2}):(\d{2}):(\d{2})\.(\d{3})'


def clock_ms(groups):
    h,m,s,ms=map(int,groups)
    if h>23 or m>59 or s>59:raise ValueError('Unexpected clock component')
    return ((h*60+m)*60+s)*1000+ms


def read_texhype_native(archive,record_prefix):
    prefix=record_prefix.rstrip('/')+'/'
    with zipfile.ZipFile(archive) as z:
        adc=z.read(prefix+'ADC.TXT').decode('ascii');button=z.read(prefix+'Button.TXT').decode('ascii')
    values=[];times=[]
    for line_number,l in enumerate(adc.splitlines(),1):
        if not l.strip():continue
        m=re.fullmatch(r'\s*(-?\d+);'+STAMP+r'\s*',l)
        if not m:raise ValueError(f'Unrecognized ADC line {line_number}; do not silently discard or invent clock repair')
        values.append(int(m.group(1)));times.append(clock_ms(m.groups()[1:]))
    buttons=[clock_ms(m.groups()) for m in re.finditer(STAMP,button)]
    remainder=re.sub(STAMP,'',button)
    if remainder.strip('\x00\r\n \t'):raise ValueError('Unexpected non-padding button text')
    t=np.asarray(times,dtype=np.int64);b=np.asarray(buttons,dtype=np.int64)
    return {'record_prefix':prefix,'adc_counts':np.asarray(values,dtype=np.int64),'stored_clock_ms':t,
            'relative_seconds':(t-t[0])/1000 if t.size else np.array([]),'button_clock_ms':b,
            'button_relative_seconds':(b-t[0])/1000 if t.size else np.array([]),
            'nominal_sampling_hz':10,'clock_origin':'HH:MM:SS.mmm, no date/timezone or clock-origin guarantee',
            'button_meaning':'Participant inhalation-peak press, not clinical respiratory event',
            'clinical_event_labels':None,'timebase_training_ready':False}


def read_texhype_derived_segments(archive,member):
    with zipfile.ZipFile(archive) as z:rows=list(csv.reader(io.StringIO(z.read(member).decode('ascii'))))
    if rows[0]!=[str(i) for i in range(300)]+['BPM']:raise ValueError('Unexpected derived segment header')
    a=np.asarray(rows[1:],dtype=float)
    if a.ndim!=2 or a.shape[1]!=301:raise ValueError('Malformed derived matrix')
    return {'signals':a[:,:300],'bpm_labels':a[:,300],'original_clock_mapping':None,
            'clinical_event_labels':None,'is_original_recording':False}

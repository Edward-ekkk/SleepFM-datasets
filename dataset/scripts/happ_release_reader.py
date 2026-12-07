"""HAPP released 1-Hz numeric parameters: preserve clock order and preprocessing limits."""
import csv,re
from pathlib import Path
import numpy as np

COLUMNS=('Altitude','Time','SPO2','Heart rate','Respiratory rate','O2','N2','CO2','other')
NUMERIC=tuple(x for x in COLUMNS if x!='Time')

def read_happ(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.reader(f))
    if tuple(rows[0])!=COLUMNS:raise ValueError('Unexpected HAPP header')
    if any(len(r)!=len(COLUMNS) for r in rows[1:]):raise ValueError('Unexpected field count')
    t=[];values=[]
    for r in rows[1:]:
        if not re.fullmatch(r'\d{1,2}:\d{2}:\d{2}',r[1]):raise ValueError('Unexpected clock format')
        h,m,s=map(int,r[1].split(':'))
        if not (0<=h<24 and 0<=m<60 and 0<=s<60):raise ValueError('Invalid clock')
        t.append(h*3600+m*60+s);values.append([float(v) if v else np.nan for i,v in enumerate(r) if i!=1])
    if not t:raise ValueError('Empty record')
    t=np.asarray(t,dtype=np.int64);v=np.asarray(values)
    return {'time_of_day_seconds':t,'original_time_strings':[r[1] for r in rows[1:]],'values':v,
            'parameters':{name:v[:,i] for i,name in enumerate(NUMERIC)},
            'nominal_sample_rate_hz':1,'absolute_dates_and_timezones_established':False,
            'unmodified_row_order':True,'nonincreasing_time_steps':int(np.sum(np.diff(t)<=0)),
            'respiratory_rate_is_not_respiration_waveform':True,
            'author_reports_forward_filling_before_release':True,'missing_point_ground_truth_available':False,
            'clinical_event_labels':None,'timebase_training_ready':False}

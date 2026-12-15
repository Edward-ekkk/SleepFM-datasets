"""Read the verified short EDF fixture and inspect independent event exports.
The 32 Hz arrays are physical units for reader tests; no training normalization.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime,timedelta
from hashlib import sha256
import io
import json
import math
from pathlib import Path

import numpy as np
import requests
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
TARGETS=('Nasal Pressure','Saturation','Chest','Abdomen')
EVENTS=('A. Obstructive','Hypopnée','A. Centrale','A. Mixte')


def fetch(spec):
    r=requests.get(spec['url'],timeout=(12,45))
    r.raise_for_status()
    b=r.content
    if len(b)!=spec['bytes'] or sha256(b).hexdigest()!=spec['sha256']:
        raise ValueError('Unexpected release file')
    return b


def edf(data):
    # This file uses UTF-8 in some fixed-width electrode labels.
    # Split fields by byte width before decoding individual labels.
    count=int(data[252:256])
    offset=256
    fields=[]
    for width in (16,80,8,8,8,8,8,80,8,32):
        fields.append([data[i:i+width].rstrip().decode('utf8',errors='replace')
                       for i in range(offset,offset+count*width,width)])
        offset+=count*width
    assert offset==int(data[184:192]) and data[192:197]==b'EDF+C'
    blocks,seconds=int(data[236:244]),float(data[244:252])
    assert blocks==12 and seconds==10.
    start=datetime.strptime(data[168:184].decode('ascii'),'%d.%m.%y%H.%M.%S')
    ends=np.cumsum([0]+list(map(int,fields[8])))
    assert offset+2*blocks*ends[-1]==len(data)
    records=np.frombuffer(data,dtype='<i2',offset=offset).reshape(blocks,ends[-1])
    def channel(label):
        assert fields[0].count(label)==1
        i=fields[0].index(label)
        return records[:,ends[i]:ends[i+1]],i
    for j,block in enumerate(channel('EDF Annotations')[0]):
        # Verify timekeeping and absence of embedded event labels.
        assert block.tobytes().rstrip(b'\x00')==('+'+str(10*j)).encode()+b'\x14\x14\x14'
    out=[]
    signals={}
    for label,hz,expected_unit in zip(TARGETS,(200,3,25,25),('cmH2O','%','V','V')):
        z,i=channel(label)
        assert z.shape==(blocks,10*hz) and fields[2][i]==expected_unit
        codes=z.ravel()
        pmin,pmax,dmin,dmax=[float(fields[k][i]) for k in range(3,7)]
        assert dmax>dmin and pmax>pmin and codes.min()>dmin and codes.max()<dmax
        v=pmin+(codes.astype('f8')-dmin)*((pmax-pmin)/(dmax-dmin))
        if label=='Saturation':
            assert np.all((v>0)&(v<=100))
            a=v[np.arange(120*32,dtype='i8')*hz//32]
        else:
            d=math.gcd(32,hz)
            a=resample_poly(v,32//d,hz//d)
        assert np.isfinite(a).all() and np.ptp(a)>0
        out.append(a)
        signals[label]=dict(hz=hz,unit=expected_unit,samples=len(v),distinct_codes=len(np.unique(codes)),
                            digital_rail_hits=int(((codes==dmin)|(codes==dmax)).sum()),
                            minimum=float(v.min()),maximum=float(v.max()))
    x=np.array(out,dtype='<f4')
    assert x.shape==(4,3840)
    return x,start,dict(duration_seconds=120,blocks=blocks,clock_step_seconds=10,embedded_event_count=0,
                         channels=signals,input_shape=list(x.shape),full_contexts_after_standard_trim=0)


def read_example():
    """Get a 4 x 3840 array. Saturation is percent. No labels are attached."""
    m=json.loads((HERE/'sources.json').read_bytes())
    return edf(fetch(m['primary']['subject1.edf']))[0]


def inspect_csv(data,start):
    table=csv.reader(io.StringIO(data.decode('utf16')))
    assert next(table)[2]=='Événement' and next(table)[3]=='[s]'
    labels=Counter()
    overlap=resp_overlap=0
    end=start+timedelta(seconds=120)
    for row in table:
        if not row:
            continue
        a,b=[datetime.strptime(t,'%d/%m/%Y %H:%M:%S') for t in row[:2]]
        assert b>=a and abs((b-a).total_seconds()-float(row[3]))<1
        labels[row[2]]+=1
        # Also count possible overlaps within rounding uncertainty.
        if a<end+timedelta(seconds=1) and b>start-timedelta(seconds=1):
            overlap+=1
            resp_overlap+=int(row[2] in EVENTS)
    return dict(rows=sum(labels.values()),respiratory_rows=sum(labels[k] for k in EVENTS),
        respiratory_labels={k:labels[k] for k in EVENTS},possible_overlap_with_edf=overlap,
        possible_respiratory_overlap_with_edf=resp_overlap)


def verify():
    m=json.loads((HERE/'sources.json').read_bytes())
    data={name:fetch(row) for name,row in m['primary'].items()}
    assert len(data)==4
    for copy in m['mirrors']:
        assert set(copy)==set(data)
        for f,row in copy.items():
            assert data[f]==fetch(row)
    x,start,report=edf(data.pop('subject1.edf'))
    tables={k:inspect_csv(v,start) for k,v in data.items()}
    assert all(r['possible_overlap_with_edf']==0 for r in tables.values())
    assert len({e['sha256'] for e in m['primary'].values()})==4
    return dict(edf=report,tables=tables,copies_per_file=1+len(m['mirrors']),
                unique_payloads=4,matched_events=0,training_records_added=0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    report=verify()
    print(report['edf']['input_shape'],[v['respiratory_rows'] for v in report['tables'].values()])
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

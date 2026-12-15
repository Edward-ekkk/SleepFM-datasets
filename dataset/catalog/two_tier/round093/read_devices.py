"""Inspect the PhysioNet five-device example and trace recorded zeros. No signal upload."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse
import json
import re
import numpy as np
import requests
import wfdb

HERE=Path(__file__).resolve().parent
SOURCE='https://physionet.org/files/simultaneous-measurements/'
VERSIONS=['1.0.1','1.0.2']
BELTS=['HEXOSKIN/respiration_thoracic','HEXOSKIN/respiration_abdominal']
NAMES=BELTS+['SOT/SpO2']
def digest(x):return sha256(x).hexdigest()

def get(work,rel,h=None):
    p=work/rel
    if not p.is_file():
        url=SOURCE+(rel[:5]+'/SHA256SUMS.txt' if rel.endswith('.sha') else VERSIONS[-1]+'/'+rel)
        r=requests.get(url,timeout=(12,90))
        r.raise_for_status()
        if h and digest(r.content)!=h: raise ValueError('Hash mismatch')
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(r.content)
    assert not h or digest(p.read_bytes())==h
    return p

def load_raw(path,targets):
    # These two EDF+C exports have an annotation signal as their final column.
    payload=path.read_bytes()
    assert payload[:8]==b'0       ' and payload[192:197]==b'EDF+C'
    n=int(payload[252:256])
    offset=int(payload[184:192])
    blocks=int(payload[236:244])
    length=int(payload[244:252])
    assert offset==256*(n+1) and blocks>0 and length>0
    def field(index,size=8):
        start=256+index*n
        return [payload[start+j*size:start+(j+1)*size].strip().decode('ascii') for j in range(n)]
    labels=field(0,16)
    assert labels[-1]=='EDF Annotations'
    counts=[int(v) for v in field(216)]
    assert len(payload)==offset+2*sum(counts)*blocks
    frames=np.frombuffer(payload,dtype='<i2',offset=offset).reshape(blocks,sum(counts))
    for i,row in enumerate(frames[:,-counts[-1]:]):
        clock=row.tobytes().split(b'\x14',1)[0]
        assert float(clock)==i*length
    data={}
    for name in targets:
        assert labels.count(name)==1
        k=labels.index(name)
        a=sum(counts[:k])
        digital=frames[:,a:a+counts[k]].reshape(-1)
        lo,hi,first,last=[float(field(i)[k]) for i in (104,112,120,128)]
        if name=='SpO2':
            assert (lo,hi,first,last)==(0,128,0,4095)
        assert first<last and first<=digital.min()<=digital.max()<=last
        data[name]=(counts[k]/length,lo+(digital.astype(float)-first)*(hi-lo)/(last-first))
    return data,dict(data_records=blocks,seconds_per_record=length,seconds=blocks*length,tal_clock_checked=blocks)

def runs(mask):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
    return [[int(a),int(b)]for a,b in edges]

def stats(values,hz,oxygen):
    o=dict(hz=hz,samples=len(values),finite=int(np.isfinite(values).sum()),
           minimum=float(np.nanmin(values)),maximum=float(np.nanmax(values)))
    if oxygen:
        spans=runs(values==0)
        o.update(zeros=int((values==0).sum()),zero_runs=len(spans),
                 longest_zero_seconds=max(((b-a)/hz for a,b in spans),default=0),
                 zero_samples_inside=int(sum(b-a for a,b in spans if a>0 and b<len(values))),
                 zero_run_intervals_samples=spans,over_100=int((values>100).sum()))
    return o

def aligned(path):
    """Return the author's three aligned channels in Thor, Abdo, SpO2 order. No imputation."""
    h=wfdb.rdheader(str(path))
    assert h.fs==256 and all(h.sig_name.count(k)==1 for k in NAMES)
    r=wfdb.rdrecord(str(path),channels=[h.sig_name.index(k) for k in NAMES])
    assert list(r.sig_name)==NAMES and r.p_signal.shape==(h.sig_len,3)
    return r.p_signal.T,r.fs

def run(work):
    assert __debug__
    verified=[]
    for t in VERSIONS:
        blob=get(work,t+'.sha','a7c582a35f2bed3564dd6baa6611fdecb3d9ecae719d29945570754a2ccddc37').read_bytes()
        verified.append({k:h for h,k in (line.split(None,1)for line in blob.decode().splitlines())})
    assert verified[0]==verified[1] and len(verified[1])==122
    manifest=verified[1]
    inventory=[]
    for k,h in sorted(manifest.items()):
        need=(k.startswith('generated_data/') and not k.endswith('.dat')) or k in (
            'generated_data/x001.dat','raw_data/x001_HX.edf','raw_data/x001_SOT.edf')
        assert re.fullmatch(r'[A-Za-z0-9_./]+',k) and '..' not in k and not k.startswith('/')
        row=dict(path=k,url=SOURCE+VERSIONS[-1]+'/'+k,sha256=h,checked_body=need)
        if need: row['bytes']=get(work,k,h).stat().st_size
        inventory.append(row)
    records=[]
    for count in range(1,14):
        key=f'x{count:03d}'
        base=work/'generated_data'/key
        h=wfdb.rdheader(str(base))
        atr,aux=(wfdb.rdann(str(base),tag)for tag in ('atr','aux'))
        for ann in (atr,aux):
            assert np.all(np.diff(ann.sample)>=0)
        records.append(dict(id=key,fs=h.fs,n=h.sig_len,seconds=h.sig_len/h.fs,
            signal_count=len(h.sig_name),found=[k for k in NAMES if k in h.sig_name],
            flow_label_matches=[k for k in h.sig_name if re.search('airflow|nasal|thermistor|air flow',k,re.I)],
            beat_labels=Counter(atr.symbol),beats_out_of_bounds=int(((atr.sample<0)|(atr.sample>=h.sig_len)).sum()),
            phase_annotations=list(zip(aux.sample.tolist(),aux.aux_note)),
            phases_out_of_bounds=int(((aux.sample<0)|(aux.sample>=h.sig_len)).sum())))
    x,fs=aligned(work/'generated_data/x001')
    aligned_stats={name:stats(y,fs,k==2) for k,(name,y) in enumerate(zip(NAMES,x))}
    raw={}
    for suffix,names in [('HX',['4129:resp_thorac','4130:resp_abdomi']),('SOT',['SpO2'])]:
        signals,info=load_raw(work/'raw_data'/('x001_'+suffix+'.edf'),names)
        info['signals']={name:stats(y,rate,name=='SpO2') for name,(rate,y) in signals.items()}
        raw[suffix]=info
    return dict(origin=SOURCE,versions=VERSIONS,identical_manifest_rows=len(manifest),
        public_checks=sum(r['checked_body'] for r in inventory),body_bytes=sum(r.get('bytes',0) for r in inventory),
        aligned_seconds=sum(r['seconds']for r in records),total_beats=sum(sum(r['beat_labels'].values()) for r in records),
        phase_marks=sum(len(r['phase_annotations'])for r in records),headers=records,
        sample_raw=raw,sample_aligned=aligned_stats),inventory

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    args=p.parse_args()
    report,files=run(args.work)
    for name,values in [('devices',report),('files',files)]:
        (HERE/(name+'.json')).write_text(json.dumps(values,indent=2)+'\n',encoding='utf8',newline='\n')
    print({k:v for k,v in report.items()if k not in ('sample_raw','sample_aligned','headers')})

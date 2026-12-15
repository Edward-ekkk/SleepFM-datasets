"""Static public receipts and local-only readers. No patient fields are exported."""
from collections import Counter
from hashlib import sha256,sha1,md5
from io import BytesIO
from pathlib import Path
import json,sys,csv
from zipfile import ZipFile
from xml.etree import ElementTree
import numpy as np
import requests
from scipy.io import loadmat

HERE=Path(__file__).resolve().parent
def info():return json.loads((HERE/'receipts.json').read_bytes())
def save(name,data):
    (HERE/(name+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8',newline='\n')

def get(work,r):
    assert __debug__
    f=work/r['cache']
    assert f.parent==work and r['url'].startswith('https://')
    if f.exists():b=f.read_bytes()
    else:
        t=requests.get(r['url'],timeout=(12,180))
        t.raise_for_status()
        b=t.content
    assert len(b)==r['size'] and sha256(b).hexdigest()==r['sha256']
    if 'blob' in r:assert sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==r['blob']
    if not f.is_file():f.write_bytes(b)
    return b

def fields(b):
    assert b[:8].strip()==b'0'
    ns=int(b[252:256]);start=int(b[184:192]);n=int(b[236:244]);sec=float(b[244:252])
    assert start==256*(1+ns)
    def col(base,size=8):
        x=256+ns*base
        return [b[x+k*size:x+(k+1)*size].decode('latin1').strip()for k in range(ns)]
    counts=list(map(int,col(216)))
    assert start+2*n*sum(counts)==len(b)
    return col,counts,start,n,sec

def stage_only(work):
    files={r['path']:get(work,r)for r in info()['osa']}
    b=files['combined.edf'];col,_,start,n,sec=fields(b)
    assert len(b)==start and n==0
    names=Counter(col(0,16))
    stages={}
    for k,x in files.items():
        if not k.endswith('.rml'):continue
        root=ElementTree.fromstring(x)
        assert {t.tag for t in root.iter()}=={'root','User','Machine','Stage'}
        stages[k]={}
        for group in root:
            starts=[int(z.attrib['Start'])for z in group]
            stages[k][group.tag]=dict(changes=len(starts),types=Counter(z.attrib['Type']for z in group),
              backwards=int((np.diff(starts)<0).sum()),first=starts[0],last=starts[-1])
    return dict(edf_header_bytes=start,payload_bytes=len(b)-start,records=n,seconds=sec*n,
        header_signal_count=sum(names.values()),header_label_counts=names,scoring=stages,respiratory_events=0,usable_windows=0)

def seconds(txt):
    return sum(a*int(z)for a,z in zip((3600,60,1),txt.split(':')))

def night(work,rows,seq):
    archive=next(r for r in rows if r['path'].endswith('.zip'))
    with ZipFile(BytesIO(get(work,archive))) as f:
        assert len(f.infolist())==1
        entry=f.infolist()[0]
        assert entry.filename.endswith('.edf') and entry.file_size<150_000_000
        b=f.read(entry)
        assert len(b)==entry.file_size
    col,counts,start,n,sec=fields(b)
    assert n>0 and sec==1
    names=col(0,16)
    assert len(names)==10 and len(set(names))==10
    data=np.frombuffer(b,dtype='<i2',offset=start).reshape(n,sum(counts))
    signal_checks={}
    for i,(name,hz)in enumerate(zip(names,counts)):
        assert hz in (50,250,10)
        block=data[:,sum(counts[:i]):sum(counts[:i+1])].astype('i4')
        lo,hi=int(col(120)[i]),int(col(128)[i])
        assert lo<=block.min() and hi>=block.max()
        constant=np.ptp(block,axis=1)==0
        signal_checks[name]=dict(hz=hz,samples=n*hz,constant_seconds=int(constant.sum()),
            endpoint_samples=int(((block==lo)|(block==hi)).sum()),
            digital_sha256=sha256(block.astype('<i4').tobytes()).hexdigest())
    txt=next(r for r in rows if r['path'].endswith('.txt'))
    raw=get(work,txt).decode('utf8').splitlines()
    assert raw[17].startswith('Sleep Stage\t')
    table=[v.split('\t')for v in raw[18:]]
    assert all(v[0]==v[2]and int(v[3])==30 for v in table)
    t=[seconds(v[1]) for v in table]
    assert np.all(np.diff(t)%86400==30)
    delta=(t[0]-seconds(b[168:176].decode().replace('.',':'))+43200)%86400-43200
    codes={'SLEEP-MT':-1,'SLEEP-S0':0,'SLEEP-S1':1,'SLEEP-S2':2,'SLEEP-S3':3,'SLEEP-REM':4}
    labels=np.array([codes[z[0]] for z in table])
    result=dict(index=seq,edf_sha256=sha256(b).hexdigest(),edf_bytes=len(b),seconds=n,
        channels=signal_checks,epochs=len(table),stage_counts=Counter(v[0] for v in table),
        stage_seconds=30*len(t),duration_difference_s=n-30*len(t),
        txt_minus_edf_clock_seconds_nearest_day=delta,absolute_alignment_confirmed=False,eligible_supervision_windows=0)
    mat=next((r for r in rows if r['path'].endswith('.mat')),None)
    if mat:
        z=loadmat(BytesIO(get(work,mat)))
        vec=z['label_vec'].reshape(-1)
        times=z['time_s'].reshape(-1)
        assert np.array_equal(vec[:-1],labels) and vec[-1]==labels[-1]
        assert np.array_equal(times,np.arange(len(labels)+1)*30)
        result['mat_check']=dict(entries=len(vec),matches_txt_excluding_endpoint=True,
            extra_entry='last label repeated at the right boundary; not an extra epoch')
    # Only compare the pseudonym locally. No original identifier goes into the report.
    assert raw[2].startswith('Patient ID: ')and raw[2][12:].strip()
    return result,raw[2]

def headband(work):
    files=info()['dreem']
    groups=sorted(r['path'][:-4]for r in files if r['path'].endswith('.zip'))
    out=[night(work,[r for r in files if r['path'].startswith(prefix)],i+1) for i,prefix in enumerate(groups)]
    return dict(records=[v[0]for v in out],distinct_export_ids=len({v[1]for v in out}),distinct_edf_blobs=len({v[0]['edf_sha256']for v in out}))

def copd(work):
    row=info()['copd']
    b=get(work,row)
    assert md5(b).hexdigest()==row['md5']
    tables=[];signals=Counter()
    with ZipFile(BytesIO(b))as f:
        for mem in f.infolist():
            if mem.is_dir():continue
            assert mem.filename.endswith('.csv')and mem.file_size<4_000_000
            it=csv.reader(f.read(mem).decode('utf8').splitlines(),delimiter=';')
            assert next(it)==[str(i)for i in range(256)]+['copd']
            data=np.array(list(it),dtype=float)
            x=data[:,:-1]
            assert x.shape[1]==256 and np.isfinite(data).all()
            signals.update(sha256(z.astype('<f8').tobytes()).hexdigest() for z in x)
            tables.append(dict(rows=len(x),constant_rows=int((np.ptp(x,axis=1)==0).sum()),
                                  target_counts=Counter(str(z) for z in data[:,-1])))
    return dict(tables=tables,samples_per_row=256,distinct_rows=len(signals),total_rows=sum(signals.values()),
                seconds_per_row_verified=False,contains_event_times=False)
if __name__=='__main__':
    work=Path(sys.argv[1]);work.mkdir(exist_ok=True,parents=True)
    save('rml_checks',stage_only(work))
    save('headband_checks',headband(work))
    save('copd_checks',copd(work))

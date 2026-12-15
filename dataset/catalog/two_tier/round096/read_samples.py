"""Reproduce sensor timing checks. Do not publish original device file names or clock times."""
import sys,csv,json
from pathlib import Path
from hashlib import md5,sha256
from zipfile import ZipFile
from io import BytesIO,TextIOWrapper,StringIO
from datetime import datetime
import requests
import numpy as np

here=Path(__file__).resolve().parent
def read_files(work):
    work.mkdir(parents=True,exist_ok=True)
    for r in json.loads((here/'receipts.json').read_bytes()):
        partial=r.get('partial',False)
        n=r.get('read_bytes',r['size'])
        f=work/(r['md5']+('.chunk' if partial else ''))
        if f.parent!=work or not r['url'].startswith(('https://ndownloader.figshare.com/','https://zenodo.org/')):
            raise ValueError('Check receipt')
        if f.exists():
            b=f.read_bytes()
        else:
            headers={'Range':f'bytes=0-{n-1}','Accept-Encoding':'identity'}if partial else {}
            with requests.get(r['url'],headers=headers,stream=True,timeout=(10,180))as resp:
                resp.raise_for_status()
                b=next(resp.iter_content(chunk_size=n))if partial else resp.content
        if len(b)!=n or sha256(b).hexdigest()!=r['sha256'] or (not partial and md5(b).hexdigest()!=r['md5']):
            raise ValueError('Sample digest mismatch')
        if not f.exists():f.write_bytes(b)
        yield r['name'],b

def wearable(b):
    out=[]
    with ZipFile(BytesIO(b))as z:
        assert sum(f.file_size for f in z.infolist())<400*1024**2
        assert z.testzip() is None
        for name in z.namelist():
            if not name.endswith('.csv'):continue
            kind=name.split('.')[-2]
            if kind not in ('ppg','wristband_accel','shoepod_accel','biometrics','sleep'):continue
            with z.open(name)as f:
                fields=f.readline().decode().strip().split(',')
                if fields[0]!='ts':
                    rows=list(csv.reader(TextIOWrapper(f,encoding='utf8')))
                    row=dict(kind=kind,rows=len(rows))
                    if kind=='biometrics':
                        heights=np.array([float(z[fields.index('spo2')] or 'nan')for z in rows])
                        row.update(finite_spo2=int(np.isfinite(heights).sum()),zero_spo2=int((heights==0).sum()))
                    out.append(row)
                    continue
                times=np.fromiter((int(line.partition(b',')[0])for line in f if line.strip()),np.int64)
                if len(times)<2:
                    out.append(dict(kind=kind,rows=len(times)))
                    continue
                step=np.diff(times)
                # Infer scale by the order of magnitude of the integer epoch field.
                denominator=10**9 if times[0]>10**17 else 1000
                ordered=np.unique(times)
                dt=np.diff(ordered)/denominator
                out.append(dict(kind=kind,rows=len(times),assumed_ticks_per_second=denominator,
                    span_seconds=float((times.max()-times.min())/denominator),
                    consecutive_same_timestamp=int((step==0).sum()),raw_reversals=int((step<0).sum()),
                    distinct_times=len(ordered),median_distinct_step_seconds=float(np.median(dt)),
                    distinct_intervals_over_1s=int((dt>1).sum()),longest_distinct_interval_seconds=float(dt.max())))
    return out

def compare_optical(b):
    with ZipFile(BytesIO(b))as z:
        streams=[]
        summary=[]
        for name in z.namelist():
            if not name.endswith('.ppg.csv'):continue
            with z.open(name)as file:
                header=file.readline().strip().split(b',')
                assert header[:3]==[b'ts',b'ir',b'red']
                dtype=[('ts','i8'),('ir','f8'),('red','f8')]
                def parse(row):
                    u,v,r,*_=row.rstrip().split(b',')
                    return (int(u),float(v or b'nan'),float(r or b'nan'))
                x=np.fromiter((parse(row)for row in file if row.strip()),dtype=dtype)
            streams.append(x)
            starts=np.r_[x['ts'][0],x['ts'][1:][np.diff(x['ts'])>10**9]]
            summary.append(dict(blocks=len(starts),start_intervals_120s_within_50ms=int((abs(np.diff(starts)-120*10**9)<=50000000).sum()),
                    rows_missing_ir_or_red=int((~(np.isfinite(x['ir'])&np.isfinite(x['red']))).sum())))
        a,b=streams
        t,i,j=np.intersect1d(a['ts'],b['ts'],return_indices=True)
        mask=np.isfinite(a['ir'][i])&np.isfinite(a['red'][i])&np.isfinite(b['ir'][j])&np.isfinite(b['red'][j])
        both=(a['ir'][i]==b['ir'][j])&(a['red'][i]==b['red'][j])
        return dict(streams=summary,shared_ticks=len(t),paired_nonmissing=int(mask.sum()),equal_ir_and_red=int((both&mask).sum()))

def respirations(b):
    with ZipFile(BytesIO(b)) as z:
        assert sum(f.file_size for f in z.infolist())<5*1024**2
        assert z.testzip() is None
        def get(name):return np.loadtxt(BytesIO(z.read('figshare/signal_'+name+'.csv')),skiprows=1,delimiter=',')
        real=get('volunteers')
        model=get('phantom')
        assert real.shape[1]==11 and model.shape[1]==3
        assert np.isfinite(real).all() and np.isfinite(model).all()
        assert all(np.allclose(np.diff(v[:,0]),.03)for v in (real,model))
        changes=np.flatnonzero(model[:,1]!=model[:,2])
        return dict(volunteer_samples_per_series=len(real),volunteers=10,
                    distinct_series=len(set(row.tobytes()for row in real[:,1:].T)),
                    nonconstant=int((np.ptp(real[:,1:],axis=0)>0).sum()),
                    nominal_step_s=.03,last_timestamp_s=float(real[-1,0]),phantom_samples=len(model),
                    changed_phantom_times_s=model[changes,0].tolist())

def ms(t):
    d=datetime.strptime(t if '.' in t else t+'.0' ,'%H:%M:%S.%f')
    return ((d.hour*60+d.minute)*60+d.second)*1000+d.microsecond//1000
def heartbeat(b):
    rows=list(csv.DictReader(StringIO(b.decode())))
    ticks=np.array([ms(r['Time']) for r in rows])
    rr=np.array([float(r['RR Interval(ms)']) if r['RR Interval(ms)'].strip() not in ('','-') else np.nan for r in rows])
    dt=np.diff(ticks)
    wraps=dt<-(12*3600*1000)
    dt[wraps]+=24*3600*1000
    return dict(marks=len(rows),midnight_wraps=int(wraps.sum()),nonpositive_steps=int((dt<=0).sum()),
                span_seconds=float(dt.sum()/1000),rr_missing=int(np.isnan(rr).sum()),rr_checks=int(np.isfinite(rr[1:]).sum()),rr_within_one_ms=int((abs(dt-rr[1:])<=1).sum()))
def main(work):
    output={'beats':{},'prefixes':{}}
    first=[]
    for name,b in read_files(work):
        if name=='respiratory_signals.zip':output['breathing']=respirations(b)
        elif name.endswith('.zip'):
            output['biostrap']=wearable(b)
            output['optical_compare']=compare_optical(b)
        elif name.endswith('heartbeat.csv'):output['beats'][name]=heartbeat(b)
        elif name.endswith('.chunk')or name.endswith('.csv'):
            rows=list(csv.reader(b.decode().splitlines()[:-1]))
            ticks=np.array([ms(r[0]) for r in rows[1:]])
            first.append(ticks[0])
            output['prefixes'][name]=dict(signal_columns=len(rows[0])-1,rows=len(ticks),step_ms=np.unique(np.diff(ticks)).tolist())
        elif name.endswith('.xlsx'):
            with ZipFile(BytesIO(b))as z:assert z.testzip()is None
        elif name.endswith('.py'):assert b'read_raw_data_from_csv' in b
    assert len(first)==2
    output['same_start_in_both_headers']=bool(first[0]==first[1])
    (here/'checks.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')

if __name__=='__main__':main(Path(sys.argv[1]))

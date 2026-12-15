"""Read bounded ranges of the free PhysioNet 2018 matrices. Run with assertions enabled."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import sys
import time

import numpy as np
import requests
from scipy.signal import resample_poly
from plan import read,build,HERE,PREV,WIDTH
sys.path.insert(0,str(PREV))
from restore import H,H2,screen

def digest(b):
    return sha256(b).hexdigest()

def save(file,doc):
    file.write_text(json.dumps(doc,indent=2)+'\n',encoding='utf8',newline='\n')

def get_segment(session,row,s,etag):
    ns=row['samples_per_channel']
    begin=max(0,s//32-1)*200
    stop=min(ns,((s+WIDTH+31)//32+1)*200)
    lo=24+26*begin
    hi=24+26*stop-1
    expected=f"bytes {lo}-{hi}/{row['source_bytes']}"
    headers={'Accept-Encoding':'identity','Range':f'bytes={lo}-{hi}'}
    if etag: headers['If-Match']=etag
    for retry in range(4):
        try:
            with session.get(row['official_waveform'],headers=headers,timeout=(12,75),stream=True) as r:
                r.raise_for_status()
                if r.status_code!=206 or r.headers.get('Content-Range')!=expected:
                    raise ValueError((row['record_id'],expected,r.status_code,r.headers.get('Content-Range')))
                tag=r.headers['ETag']
                assert not tag.startswith('W/') and (not etag or etag==tag)
                data=r.content
                assert len(data)==hi-lo+1
                return begin,data,tag
        except requests.RequestException:
            if retry==3: raise
            time.sleep(2**retry)

def convert(row,fields,s,begin,data):
    name=row['record_id']
    native=np.frombuffer(data,dtype='<i2').reshape(-1,13)
    shift=s-begin//200*32
    result=np.empty((4,WIDTH),dtype='<f4')
    for k,(role,lead) in enumerate(zip(screen.ROLES,('AIRFLOW','SaO2','CHEST','ABD'))):
        (col,)=[j for j,f in enumerate(fields) if f[-1]==lead]
        meta=fields[col]
        gain=re.fullmatch(r'([^(/]+)(?:\(([-+]?\d+)\))?/.*',meta[2])
        assert len(meta)==9 and meta[:2]==[name+'.mat','16+24'] and gain is not None
        v=(native[:,col].astype(np.float64)-int(gain[2] or meta[4]))/float(gain[1])
        h=H2 if role in [d['channel'] for d in row['refined_filter']] else H
        result[k]=(v[np.arange(shift,shift+WIDTH,dtype=np.int64)*200//32] if k==1 else
                   resample_poly(v,4,25,window=h)[shift:shift+WIDTH])
    return result

def run(tmp,control_only=False):
    assert __debug__
    tmp.mkdir(exist_ok=True,parents=True)
    jobs=defaultdict(list)
    plan=build()
    assert json.loads((HERE/'plan.json').read_bytes())==plan
    for j in plan['jobs']: jobs[j['query']].append(j['start'])
    inputs={q['record_id']:q for q in read('inputs')}
    archives={q['record_id']:q for q in read('archives')['records']}
    rows=read('restored')['records']
    controls=[r['record_id'] for r in rows if r['refined_filter'] or r['ordinal']==128]
    def restore(row):
        name=row['record_id']
        path=tmp/(name+'.json')
        q=inputs[name]
        samples=row['samples_per_channel']
        assert row['source_bytes']==24+26*samples and q['shape'][1]==samples//200*32
        assert row['source_mat_sha256']==q['source_file_sha256']['.mat'] and row['clock_offset_seconds']==0
        assert not row['default_filter_fallback']
        header=screen.fetch(row['official_header'],q['source_file_sha256']['.hea'])
        lines=header.decode('ascii').splitlines()
        assert lines[0].split()[:4]==[name,'13','200',str(samples)]
        fields=[v.split() for v in lines[1:] if v.strip() and not v.startswith('#')]
        starts=[t['start_seconds']*32 for t in q['templates']] if name in controls else []
        needed=sorted(set(starts+jobs[name]))
        old=json.loads(path.read_bytes()) if path.exists() else []
        entries={r['start']:r for r in old}
        signal={}
        tag=None
        with requests.Session() as session:
            for s in needed:
                assert 0<=s<=q['shape'][1]-WIDTH
                f=tmp/(name+'_'+str(s)+'.npy')
                if s in entries and f.exists():
                    info=entries[s]
                    assert tag is None or tag==info['etag']
                    tag=info['etag']
                    x=np.load(f,allow_pickle=False)
                    assert x.shape==(4,WIDTH) and digest(x.tobytes())==info['signal_sha256']
                else:
                    origin,data,tag=get_segment(session,row,s,tag)
                    x=convert(row,fields,s,origin,data)
                    np.save(f,x,allow_pickle=False)
                    entries[s]=dict(start=s,etag=tag,byte_start=24+26*origin,byte_count=len(data),
                                    range_sha256=digest(data),signal_sha256=digest(x.tobytes()))
                    save(path,list(entries.values()))
                signal[s]=x
        assert set(needed)==set(entries)
        for a,b in zip(needed,needed[1:]):
            if b-a<WIDTH:
                assert signal[a][:,b-a:].tobytes()==signal[b][:,:WIDTH-b+a].tobytes()
        check=None
        if starts:
            check=digest(np.stack([signal[t] for t in starts]).tobytes())
            assert check==archives[name]['waveform_member_sha256'],(name,check)
        return dict(query=name,header_sha256=digest(header),control_sha256=check,slices=[entries[s] for s in needed])
    ordered=sorted(rows,key=lambda r:r['record_id'] not in controls)
    if control_only: ordered=ordered[:len(controls)]
    results=[]
    with ThreadPoolExecutor(4) as pool:
        for i,row in enumerate(pool.map(restore,ordered),1):
            results.append(row)
            if i<=4 or i%8==0: print(i,row['query'],row['control_sha256'],flush=True)
    if not control_only:
        ranges=[s for r in results for s in r['slices']]
        save(HERE/'slices.json',dict(queries=len(results),ranges=len(ranges),range_bytes=sum(s['byte_count'] for s in ranges),
             controls=controls,results=results))
        print(len(ranges),sum(s['byte_count'] for s in ranges))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tmp',type=Path)
    parser.add_argument('--controls',action='store_true')
    args=parser.parse_args()
    run(args.tmp,args.controls)

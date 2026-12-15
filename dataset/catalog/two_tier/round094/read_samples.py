"""Read the pinned public validation samples. No EDF subject fields are exported."""
from datetime import datetime
from collections import Counter,defaultdict
from hashlib import sha1,sha256
from pathlib import Path
import json,re,sys
import numpy as np
import requests
from scipy.io import loadmat
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d

HERE=Path(__file__).resolve().parent

def verified(work,r):
    """Cache by Git blob ID. Check both the commit's blob and the independent receipt."""
    assert re.fullmatch('[a-f0-9]{40}',r['sha'])
    f=work/(r['sha']+'.body')
    if not f.is_file():
        assert r['url'].startswith('https://raw.githubusercontent.com/')
        response=requests.get(r['url'],timeout=(15,135))
        response.raise_for_status()
        b=response.content
    else:b=f.read_bytes()
    assert len(b)==r['bytes']==r['size'] and sha256(b).hexdigest()==r['sha256']
    assert sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==r['sha']
    if not f.is_file():f.write_bytes(b)
    return f

def open_edf(file):
    b=file.read_bytes()
    assert b[:8].strip()==b'0'
    n=int(b[252:256]); off=int(b[184:192]); blocks=int(b[236:244]); span=float(b[244:252])
    assert off==256*(n+1) and blocks>0
    def field(i,size=8):
        a=256+n*i
        return [b[j:j+size].decode('latin1').strip() for j in range(a,a+n*size,size)]
    labels=field(0,16)
    counts=list(map(int,field(216)))
    assert min(counts)>0 and off+blocks*2*sum(counts)==len(b)
    raw=np.frombuffer(b,dtype='<i2',offset=off).reshape(blocks,sum(counts))
    def signal(name):
        assert span>0 and labels.count(name)==1
        k=labels.index(name)
        a=sum(counts[:k])
        x=raw[:,a:a+counts[k]].reshape(-1)
        l,h,i,j=(float(field(z)[k])for z in (104,112,120,128))
        assert i<j and l<h
        y=l+(x.astype(float)-i)*(h-l)/(j-i)
        return x,y,counts[k]/span,i,j
    stamp=datetime.strptime(b[168:184].decode('ascii'),'%d.%m.%y%H.%M.%S')
    return stamp,int(span*blocks),labels,signal,raw[:,:counts[0]]

def read_mat(file):
    d=loadmat(file,variable_names=['dataset'])['dataset']
    assert d.shape==(1,132) and set(d.dtype.names)=={'EKG','PPG','Central','Obstruct','Hypo','Type'}
    counts=Counter();keys=set();bins=Counter();bad=[]; overlaps=0
    for idx,z in enumerate(d[0]):
        x=np.stack([z[k][:,0] for k in ('EKG','PPG')])
        t=np.stack([z[k][:,0] for k in ('Central','Obstruct','Hypo')])
        assert x.shape==(2,15360) and t.shape==(3,1920) and np.isin(t,[0,1]).all()
        if not np.isfinite(x).all() or (np.ptp(x,axis=1)==0).any():bad.append(idx)
        keys.add(sha256(x.astype('<f8').tobytes()).hexdigest())
        assert z['Type'].item()==int(t.any())
        overlaps+=int((t.sum(axis=0)>1).sum())
        present=[]
        for k,v in zip(('Central','Obstruct','Hypo'),t):
            bins[k]+=int(v.sum())
            if v.any():present.append(k)
        counts['+'.join(present) or 'negative']+=1
    return dict(excerpts=d.size,paired_signal_hashes=len(keys),signal_samples=15360,label_bins=1920,
        authors_code_hz=256,inferred_label_hz=32,exact_timestamps_verified=False,
        label_summary=counts,bins=bins,multiple_types_same_bin=overlaps,signal_nonfinite_or_constant_indices=bad)

def device(work,rows):
    groups=defaultdict(lambda:defaultdict(list))
    for r in rows:
        model=r['path'].split('/')[3]
        kind=r['path'][-7:-4]
        stamp,seconds,labels,sig,tal=open_edf(verified(work,r))
        d=dict(blob=r['sha'],seconds=seconds)
        if kind=='BRP':
            _,y,hz,_,_=sig('Flow.40ms')
            assert hz==25 and y.size==seconds*25
            d.update(flow_hz=hz,constant_seconds=int((np.ptp(y.reshape(-1,25),axis=1)==0).sum()),
                     signal_hash=sha256(y.astype('<f4').tobytes()).hexdigest())
        if kind in ('SAD','SA2'):
            for k in ('SpO2.1s','Pulse.1s'):
                x,y,hz,_,_=sig(k)
                assert hz==1 and len(x)==seconds
                d[k]=dict(raw_min=int(x.min()),raw_max=int(x.max()),minus_one=int((x==-1).sum()),
                          physical_min=float(y.min()),physical_max=float(y.max()))
            kind='OX'
        if kind in ('EVE','CSL'):
            assert labels[0]=='EDF Annotations'
            marks=[]
            for v in tal:
                for m in v.tobytes().split(b'\0'):
                    if b'\x14' not in m:continue
                    clock,*names=m.split(b'\x14')
                    for name in names:
                        if not name or name==b'Recording starts':continue
                        assert re.fullmatch(rb'[a-zA-Z ]+',name)
                        start,*dur=clock.split(b'\x15')
                        marks.append((float(start),float(dur[0]) if dur else 0,name.decode()))
            d['marks']=marks
        groups[model][kind].append((stamp,d))
    out={}
    for model,g in groups.items():
        assert len(g['BRP'])==len(g['PLD'])==len(g['OX'])
        joined=[]
        for (t,brp),(a,ox),(b,pld) in zip(sorted(g['BRP']),sorted(g['OX']),sorted(g['PLD'])):
            assert brp['seconds']==ox['seconds']==pld['seconds'] and abs((a-t).total_seconds())<60
            joined.append(dict(flow=brp,ox=ox,ox_offset_seconds=int((a-t).total_seconds()),pld_offset_seconds=int((b-t).total_seconds())))
        events=Counter(); fully=0; overlap=0
        for start,z in g['EVE']:
            for sec,dur,name in z['marks']:
                events[name]+=1
                offsets=[((start-t).total_seconds()+sec,f['seconds']) for t,f in g['BRP']]
                fully+=int(any(x>=0 and x+dur<=n for x,n in offsets))
                overlap+=int(any(x<n and x+dur>0 for x,n in offsets))
        out[model]=dict(pairs=joined,flow_seconds=sum(r['flow']['seconds']for r in joined),
            spo2_code_minus_one_seconds=sum(r['ox']['SpO2.1s']['minus_one'] for r in joined),
            device_marks=events,marks_fully_inside_one_flow_file=fully,marks_overlapping_flow=overlap,
            csl_marks=sum(len(v['marks']) for _,v in g['CSL']))
    return out

def save(name,value):
    (HERE/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')

if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[1])
    work.mkdir(exist_ok=True,parents=True)
    catalog=json.loads((HERE/'samples.json').read_bytes())
    # The report mentions MESA. Do not fetch or redistribute a possible derivative.
    if len(sys.argv)==3:
        local=Path(sys.argv[2])
        assert sha256(local.read_bytes()).hexdigest()==catalog['excerpt_audit_only']['sha256']
        save('excerpt_checks',read_mat(local))
    save('device_checks',device(work,catalog['devices']))

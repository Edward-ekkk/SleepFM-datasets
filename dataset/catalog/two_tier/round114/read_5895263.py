"""TimeBase signal-only reader for https://doi.org/10.5281/zenodo.5895263.

Run from the checked-out repository with Python, pyedflib, NumPy, SciPy and h5py.
python read_5895263.py anonymized_sample.edf
For paired four-channel float32 arrays, call read_views(path) and use the
"paired" entry. Starts are integer seconds, relative to EDF sample zero.
This script exports no waveform, literal annotation text, dates or identity.
"""
from pathlib import Path
from hashlib import sha256, md5
import sys
import json
import numpy as np
import pyedflib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from experiment_ready.common import FS, CONTEXT, TRIM, STRIDE, GEOMETRY, strict_starts, make_targets
from experiment_ready.additional_v1.build_sources import normalization
from experiment_ready.remaining_v1.build_sources import resample

KEYS=("Druck Flow","Flow Th","SPO2","RIP.Thrx","RIP.Abdom")
SAMPLES=(256,32,4,32,32)
EXPECTED="f07e8df6b6f6f621df77f9746ef5147c32eea680e2be2cb3b7c2c5278e82adea"


def run_summary(b):
    edge=np.diff(np.r_[False,b,False].astype(np.int8))
    left=np.flatnonzero(edge==1)
    spans=np.flatnonzero(edge==-1)-left
    return dict(total=int(spans.sum()),longest=int(spans.max(initial=0)),runs=len(left))


def load_native(file):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    path=Path(file)
    assert path.stat().st_size==305827908
    h=sha256()
    m=md5()
    with path.open("rb") as f:
        for v in iter(lambda:f.read(2**20),b""):
            h.update(v)
            m.update(v)
    assert h.hexdigest()==EXPECTED and m.hexdigest()=="81da21e1b788e75195897615843249d4"
    seconds=27242
    with path.open("rb") as f:
        head=f.read(9216)
    assert head[192:197]==b"EDF+C" and int(head[252:256])==35 and int(head[184:192])==len(head)
    assert int(head[236:244])==seconds and float(head[244:252])==1.
    labels=[head[256+j*16:272+j*16].decode('ascii').strip() for j in range(35)]
    base=256+35*216
    ns=[int(head[base+8*j:base+8*j+8])for j in range(35)]
    assert labels[-1]=="EDF Annotations" and ns[-1]==57 and sum(ns)==5613
    data=np.memmap(path,dtype="<i2",mode="r",offset=len(head),shape=(seconds,sum(ns)))
    # Check every EDF+ timekeeping annotation independently of the library.
    tal=data[:,-ns[-1]:].copy().view("u1")
    for i,t in enumerate(tal):
        first=bytes(t).split(b"\0",1)[0].split(b"\x14",1)[0]
        assert float(first)==i
    signals={}
    report={}
    with pyedflib.EdfReader(str(path)) as edf:
        assert edf.signals_in_file==34 and edf.getFileDuration()==seconds
        assert edf.getSignalLabels()==labels[:-1]
        onsets,lengths,texts=edf.readAnnotations()
        assert len(texts)==3 and np.all(lengths<0)
        words=[s.lower().split()for s in texts]
        assert 'beginn' in words[0] and 'messung' in words[0]
        assert words[1]==["licht","aus"] and words[2]==["licht","an"]
        assert np.allclose(onsets,[0,.74,27061.76],atol=1e-5,rtol=0)
        for label,hz in zip(KEYS,SAMPLES):
            assert labels.count(label)==1
            j=labels.index(label)
            assert ns[j]==hz and edf.getSampleFrequency(j)==hz
            start=sum(ns[:j])
            raw=data[:,start:start+hz].reshape(-1)
            assert np.array_equal(raw,edf.readSignal(j,digital=True))
            digmin,digmax=edf.getDigitalMinimum(j),edf.getDigitalMaximum(j)
            pmin,pmax=edf.getPhysicalMinimum(j),edf.getPhysicalMaximum(j)
            values=(raw.astype('f8')-digmin)*((pmax-pmin)/(digmax-digmin))+pmin
            assert np.allclose(values,edf.readSignal(j),rtol=0,atol=1e-8)
            if label=="SPO2":
                assert edf.getPhysicalDimension(j)=="%"
                invalid=(values<=0)|(values>100)
            else:
                invalid=(raw==digmin)|(raw==digmax)
            good=~invalid & np.isfinite(values)
            y,mask,method=resample(values,good,hz,seconds*FS,oxygen=(label=="SPO2"))
            signals[label]=(y,mask)
            flat=run_summary(raw[1:]==raw[:-1])['longest']+1
            stats=run_summary(invalid)
            report[label]=dict(hz=hz,conversion=method,native_samples=raw.size,
                               digital_sha256=sha256(raw.astype("<i2").tobytes()).hexdigest(),
                               invalid_native=stats, longest_invalid_seconds=stats["longest"]/hz,
                               longest_constant_seconds=flat/hz,invalid_32hz=int((~mask).sum()),
                               device_transducer_specified=bool(edf.getTransducer(j).strip()))
    return seconds,signals,report


def read_views(file):
    seconds,signals,report=load_native(file)
    possible=len(range(TRIM,seconds-TRIM-CONTEXT+1,STRIDE))
    summary=dict(sha256=EXPECTED,seconds=seconds,geometry=GEOMETRY,possible=possible,channels=report,
                 consecutive_timekeeping_records=seconds,marker_counts=dict(start=1,lights_off=1,lights_on=1),
                 manual_event_file=False,supervised_targets=0,strict_added=0)
    data={}
    for key in KEYS[:2]:
        values,masks=zip(*(signals[k]for k in [key,*KEYS[2:]]))
        data[key]=np.stack(values),np.stack(masks)
    a,b=KEYS[:2]
    assert np.array_equal(data[a][0][1:],data[b][0][1:]) and np.array_equal(data[a][1][1:],data[b][1][1:])
    shared=data[a][1]&data[b][1]
    # Attribute each missing window once. A discarded context can include several bad channels.
    combinations={}
    starts=np.arange(TRIM,seconds-TRIM-CONTEXT+1,STRIDE,dtype=np.int64)
    for key in KEYS:
        mask=signals[key][1].reshape(seconds,FS).all(axis=1)
        prefix=np.r_[0,np.cumsum(~mask)]
        combinations[key]=prefix[starts+CONTEXT]!=prefix[starts]
    reasons={}
    for idx in range(len(starts)):
        why=" + ".join(k for k in KEYS if combinations[k][idx]) or "usable"
        reasons[why]=reasons.get(why,0)+1
    summary["window_combinations"]=reasons
    summary["affected_windows"]={k:int(v.sum())for k,v in combinations.items()}
    views={}
    for mode in ("individual","paired"):
        views[mode]={}
        summary[mode]={}
        for key,(x,ok) in data.items():
            arr,valid,_=normalization(x,shared if mode=="paired" else ok)
            assert arr.shape==(4,seconds*FS)and arr.dtype==np.float32
            starts,_=strict_starts(valid,arr)
            # Explicitly unknown throughout, even where the respiratory signals look normal.
            plan=make_targets(starts,np.zeros(seconds*FS,dtype=np.uint8),np.zeros(seconds,dtype=bool),
                              np.full(seconds,-1,dtype=np.int8))
            assert not plan["center_event_all_known"].any() and np.all(plan["respiratory_target"]==-1)
            assert not plan["center_manual_sleep_known"].any()
            views[mode][key]=(arr,plan)
            summary[mode][key]=dict(signal_windows=len(starts),signal_coverage=len(starts)/possible,
                                    input_start_sha256=sha256(starts.astype("<i8").tobytes()).hexdigest())
        (x,s),(y,t)=views[mode].values()
        joint=np.intersect1d(s['input_starts_seconds'],t['input_starts_seconds'])
        summary[mode]["intersection"]=len(joint)
        if mode=="paired":
            assert len(joint)>0 and np.array_equal(s['input_starts_seconds'],t['input_starts_seconds'])
            assert np.array_equal(x[1:],y[1:],equal_nan=True)
            for start in joint:
                window=slice(start*FS,(start+CONTEXT)*FS)
                assert np.isfinite(x[:,window]).all() and np.isfinite(y[:,window]).all()
                assert np.array_equal(x[1:,window],y[1:,window])
            summary[mode]["identical_other_channels"]=True
            assert reasons["usable"]==len(joint)
    return views,summary


if __name__=="__main__":
    views,result=read_views(sys.argv[1])
    print(json.dumps(result,ensure_ascii=False,indent=2))

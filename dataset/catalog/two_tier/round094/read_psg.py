"""Build input-only contexts for the public spindle-project EDF. No pseudo-labels."""
from pathlib import Path
import json,sys
from hashlib import sha256
import pyedflib
import numpy as np
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d
from read_samples import HERE,verified,open_edf,save
sys.path.insert(0,str(HERE.parents[2]))
from experiment_ready.additional_v1.build_sources import normalization
from experiment_ready.common import strict_starts,FS,CHANNELS,STRIDE,TRIM,CONTEXT

def runs(x):
    z=np.flatnonzero(np.diff(np.r_[False,x,False])).reshape(-1,2)
    return len(z),max([0]+[int(b-a)for a,b in z])

def prepare(work):
    source=json.loads((HERE/'samples.json').read_bytes())['psg']
    f=verified(work,source)
    _,n,names,sig,_=open_edf(f)
    assert FS==32 and tuple(CHANNELS)==('Flow','SpO2','Thor','Abdo')
    assert n==53595 and 'EDF Annotations' not in names
    values=[];valid=[];stats={};flat={}
    with pyedflib.EdfReader(str(f)) as edf:
        assert edf.getSignalLabels()==names and edf.file_duration==n
        for k,name,rate in zip(CHANNELS,['Airflow','SpO2','Thorax','Abdom'],[16,1,64,64]):
            raw,y,hz,l,h=sig(name)
            idx=names.index(name)
            assert len(raw)==n*rate and rate==hz==edf.getSampleFrequency(idx)
            assert np.array_equal(raw,edf.readSignal(idx,digital=True))
            assert np.allclose(y,edf.readSignal(idx),atol=1e-9,rtol=0)
            bad=((y<=0)|(y>100)) if k=='SpO2' else ((raw<=l)|(raw>=h))
            if k=='SpO2':
                a=np.repeat(y,FS)
                mask=np.repeat(bad,FS)
            elif rate==64:
                a=resample_poly(y,1,2)
                mask=maximum_filter1d(bad.astype('u1'),size=41,mode='constant',cval=1).reshape(-1,2).any(axis=1)
            else:
                # FIR radius is 20 samples at 32 Hz. Include boundary padding.
                a=resample_poly(y,2,1)
                up=np.zeros(2*len(y),dtype='u1')
                up[::2]=bad
                mask=maximum_filter1d(up,size=41,mode='constant',cval=1).astype(bool)
            if rate>1:
                flat[k]=np.ptp(raw.reshape(n,rate).astype('i4'),axis=1)==0
            values.append(a.astype('<f4'))
            valid.append(~mask)
            stats[k]=dict(label=name,hz=rate,source_samples=len(y),source_min=float(y.min()),source_max=float(y.max()),
                source_invalid=int(bad.sum()),invalid_runs=runs(bad)[0],longest_bad_run_native_samples=runs(bad)[1],
                zero_seconds=int((raw.reshape(n,rate)==0).all(axis=1).sum()),
                constant_seconds=int(flat[k].sum())if rate>1 else None,invalid_bins_32hz=int(mask.sum()),
                native_int32_sha256=sha256(raw.astype('<i4').tobytes()).hexdigest(),
                at_32hz_sha256=sha256(values[-1].tobytes()).hexdigest())
    x=np.stack(values); valid=np.stack(valid)
    y,ok,norm=normalization(x,valid)
    starts,joint=strict_starts(ok,y)
    covered=np.zeros(n,dtype=bool);scored=np.zeros_like(covered)
    blocks=sha256()
    for start in starts:
        ctx=y[:,start*FS:(start+CONTEXT)*FS]
        assert ctx.shape==(4,2560) and np.isfinite(ctx).all()
        blocks.update(ctx.astype('<f4').tobytes())
        covered[start:start+CONTEXT]=True
        scored[start+40:start+50]=True
    possible=np.arange(TRIM,n-TRIM-CONTEXT+1,STRIDE)
    assert np.array_equal(starts,possible[np.lib.stride_tricks.sliding_window_view(joint,CONTEXT)[possible].all(axis=1)])
    report=dict(file_sha256=source['sha256'],data_seconds=n,channels=stats,normalization=norm,
        retained_seconds=n-2*TRIM,joint_seconds=int(joint[TRIM:-TRIM].sum()),max_possible_windows=len(possible),
        input_contexts=len(starts),contexts_joint_coverage_seconds=int(covered.sum()),input_centers_seconds=int(scored.sum()),
        share_of_possible_contexts=len(starts)/len(possible),window_sha256=blocks.hexdigest(),
        constant_flow_seconds_in_contexts=int((flat['Flow']&covered).sum()),
        constant_flow_longest_run_seconds=runs(flat['Flow'])[1],manual_event_supervised_windows=0,
        authenticated_label_clock=False,adult_confirmed=False,sensor_subtype_confirmed=False,
        full_training_check=False,inference=False,strict_admitted=0)
    return y,starts,report

if __name__=='__main__':
    assert __debug__
    work=Path(sys.argv[1]);work.mkdir(exist_ok=True,parents=True)
    x,starts,report=prepare(work)
    save('psg_checks',report)
    print({k:v for k,v in report.items()if k not in ('channels','normalization')})

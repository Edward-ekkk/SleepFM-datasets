"""Compare the exact copies, raw timestamp gaps, and device clocks. No sample interpolation."""
from collections import Counter
from pathlib import Path
from hashlib import sha1,sha256
from tempfile import TemporaryDirectory
from itertools import combinations
from io import BytesIO
import sys
import numpy as np
import wfdb
from signals import get,info,save

def ptt(work):
    rows=info()
    heads={r['name']:get(work,r)for r in rows['github_headers']}
    out=[]
    with TemporaryDirectory(dir=work)as tmp:
        for r in rows['physionet']:
            b=get(work,r)
            assert Path(r['name']).name==r['name']
            if r['name'] in heads:
                assert heads[r['name']]!=b and heads[r['name']].splitlines()==b.splitlines()
            assert r['blob']==sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()
            (Path(tmp)/r['name']).write_bytes(b)
        for r in rows['physionet']:
            if not r['name'].endswith('.hea'):continue
            name=Path(r['name']).stem
            base=str(Path(tmp)/name)
            rec=wfdb.rdrecord(base,physical=False)
            ann=wfdb.rdann(base,'atr')
            assert np.all((ann.sample>=0)&(ann.sample<rec.sig_len))and np.all(np.diff(ann.sample)>=0)
            assert rec.n_sig==18 and rec.fs==500 and rec.d_signal.shape==(rec.sig_len,18)
            assert sum(z.startswith('pleth_')for z in rec.sig_name)==6
            checks=[]
            for j,k in enumerate(rec.sig_name):
                x=rec.d_signal[:,j].astype('i8')
                if rec.checksum and rec.checksum[j] is not None:
                    assert (int(x.sum())-rec.checksum[j])%65536==0
                if k.startswith('pleth_'):
                    checks.append([int(x.min()),int(x.max()),int((np.diff(x)==0).sum())])
            out.append(dict(record=name,fs=rec.fs,channels=rec.sig_name,pleth_min_max_equal_adjacent=checks,
                    seconds=rec.sig_len/rec.fs,annotation_symbols=Counter(ann.symbol),marks=len(ann.sample),
                    has_continuous_spo2=any(v.lower()in ('spo2','sao2')for v in rec.sig_name)))
    return dict(records=out,total_seconds=sum(r['seconds']for r in out),
        annotations=sum(r['marks']for r in out),same_waveform_blobs=sum(z['same_blob_in_repo']for z in rows['physionet'] if z['name'].endswith('.dat')),
        changed_header_line_endings=len(heads))

def compare(w):
    times={}
    results={}
    ref={}
    chunks={}
    for row in info()['wear']:
        with np.load(BytesIO(get(w,row)),allow_pickle=False)as z:
            if 'timestamp' not in z:
                t=z['time_ms'];ecg=z['ecg_uv']
                assert t.shape==ecg.shape and np.isfinite(t).all()and np.all(np.diff(t)>0)
                k='public'if row['tag']=='69'else 'submission'
                ref[k]=(t,ecg);continue
            site=row['path'].split('_')[-2]
            t=z['timestamp']
            assert np.isfinite(t).all() and t.ndim==1
            assert np.all(t==np.round(t))
            valid=np.isfinite(z['ppg_green'])&np.isfinite(z['ppg_ir'])
            assert len(t)==len(valid)
            before=np.diff(t)
            # Only use the sorted unique time coordinates to measure coverage.
            # Never fix the raw packet ordering or synthesize a waveform here.
            ts=np.unique(t)
            times[site]=ts
            dt=np.diff(ts)
            windows=list(zip(z['overlap_start_ms'],z['overlap_end_ms']))
            assert all(b>a for a,b in windows)
            chunks[site]=windows
            results[site]=dict(samples=len(t),nonfinite=int((~valid).sum()),duplicate_times=len(t)-len(ts),
                raw_reversals=int((before<0).sum()),largest_backstep_ms=float(-before.min()),median_step_ms=float(np.median(dt)),
                gaps_over_60_seconds=int((dt>60000).sum()),publisher_overlap_intervals=len(windows))
    assert len(ref)==2 and len(times)==4
    # Cross-check the published ECG files by exact time and amplitude. A matching prefix
    # or a hash alone is insufficient when exports can be trimmed.
    t,v=ref['public'];other,y=ref['submission']
    ix=np.searchsorted(other,t)
    matched=ix<len(other)
    matched[matched]&=other[ix[matched]]==t[matched]
    same=v[matched]==y[ix[matched]]
    ecg=dict(current_samples=len(t),former_samples=len(other),shared_exact_time_ms=int(matched.sum()),
        identical_time_and_ecg_value=int(same.sum()),all_current_values_finite=bool(np.isfinite(v).all()))
    del ref,other,v,y,matched,ix
    for site,ts in times.items():
        dt=np.diff(ts)
        eligible=(dt>1000)&(dt<=60000)
        kept=[]
        for i in np.flatnonzero(eligible):
            left,right=ts[i],ts[i+1];duration=right-left
            inside=any(lo<=left<right<=hi for lo,hi in chunks[site])
            # Count only samples strictly between endpoints. Approximate expected
            # density is 100 Hz. Other timestamps do not attest waveform quality.
            def count(z):return int(np.searchsorted(z,right)-np.searchsorted(z,left,side='right'))
            ecg_samples=count(t)
            support=int(sum(count(z)>=.8*duration/10 for k,z in times.items() if k!=site))
            kept.append(dict(after_sorted_index=int(i),duration_ms=int(duration),
                             inside_publisher_overlap=bool(inside),other_sites_at_80pct_density=support,ecg_samples=ecg_samples,
                             corroborated=bool(inside and support>=2 and ecg_samples>=.8*duration*.13)))
        results[site].update(gaps_1_to_60s=len(kept),gaps_inside_overlap=sum(r['inside_publisher_overlap']for r in kept),
            others_still_sampled=sum(r['corroborated']for r in kept),
            longest_such_gap_ms=max([r['duration_ms']for r in kept if r['corroborated']]or [0]),gaps=kept)
    return dict(site_results=results,reference=ecg,
                interpretation='Timestamp coverage only. Denominator is one device stream at a time. Neither a clinical label nor proof of cause.')
if __name__=='__main__':
    work=Path(sys.argv[1]);work.mkdir(exist_ok=True,parents=True)
    save('ptt_checks',ptt(work))
    save('wear_checks',compare(work))

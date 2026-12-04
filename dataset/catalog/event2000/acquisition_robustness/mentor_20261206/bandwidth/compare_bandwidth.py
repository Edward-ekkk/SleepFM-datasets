"""Compare native and antialiased 10 Hz nasal pressure with the same night's thermal airflow."""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import zipfile
import zlib

import numpy as np
from scipy.signal import firwin, resample_poly

PROTOCOL = "282108ac20ed8a12addd05129dc235b8c3d938cf1261b8f47cfe4e4787600e77"
PAIRED_RUNNER = "f5e880a57143448549a89d38557ec8306b9afdc9c7cad3dfddfa683aa164af13"
MAIN = "cdc67dfdc8d3515653be3a475f69d847e5cfad51087a54f7ea4188a165dfb943"
GATE = "17fcb240811309c57a9bff483aac6307861c406e750bed75f51cb92e0a0a1001"
ARMS = ("pressure_50Hz", "pressure_10Hz", "thermal_10Hz")


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while data:=f.read(4*1024*1024):
            h.update(data)
    return h.hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def reduced_flow(native, companions, duration, resample, robust95, coefficients):
    usable=np.isfinite(native)
    # Replaced values are never used by accepted outputs, since their entire footprint is excluded.
    down=resample_poly(np.where(usable,native,0.),1,5,window=coefficients)
    at=np.arange(len(down),dtype=np.int64)*5
    lo,hi=at-50,at+51
    n=len(native)
    count=np.r_[0,np.cumsum(~usable)]
    good=(lo>=0)&(hi<=n)&(count[np.clip(hi,0,n)]==count[np.clip(lo,0,n)])
    series,valid,_=resample(down,good,10,duration*32)
    joint=valid&np.isfinite(series)&np.isfinite(companions).all(axis=0)
    stat=joint.copy();stat[:900*32]=False;stat[-900*32:]=False
    mu,sd=robust95(series[stat])
    flow=((series.astype(np.float64)-mu)/sd).astype('f4')
    flow[~valid]=np.nan
    return flow,joint.reshape(-1,32).all(axis=1)


def third_arm(predict,pressure,flow,starts):
    estimates=[]
    for j in range(0,len(starts),64):
        i=starts[j:j+64,None]*32+np.arange(2560)
        block=np.moveaxis(pressure[:,i],0,1).copy()
        block[:,0]=flow[i]
        assert block.dtype==np.float32 and np.isfinite(block).all()
        estimates.append(predict(block))
    return np.concatenate(estimates)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ["archive","inputs","gate","prior","roster","paired-runner","frozen-reader","model-root","dataset-code","protocol","out"]:
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    assert sha(a.protocol)==PROTOCOL and sha(a.prior)==MAIN and sha(a.paired_runner)==PAIRED_RUNNER and sha(a.gate)==GATE
    spec=importlib.util.spec_from_file_location("apsaa_paired",a.paired_runner)
    paired=importlib.util.module_from_spec(spec);spec.loader.exec_module(paired)
    frozen=paired.runtime(a.frozen_reader)
    sys.path.insert(0,str(a.dataset_code))
    from experiment_ready.additional_v1.build_sources import robust95
    from experiment_ready.remaining_v1.build_sources import resample
    prior=load(a.prior)
    source={v["record_id"]:v for v in prior['records']}
    gates=paired.load_gate(a.gate,frozen,{r['record_id']:r for r in load(a.roster)['records']})
    assert len(source)==len(gates)==32
    predict=frozen.init_frozen(a.model_root)
    fir=firwin(101,5.,fs=50.,window=('kaiser',5.0))
    runs=[]; records=[]
    with zipfile.ZipFile(a.archive) as archive:
        for rid in sorted(source):
            ref=source[rid]
            path=a.inputs/(rid+'.npz')
            meta=load(path.with_suffix('.json'))
            gate=gates[rid]
            assert gate['release_for_frozen_inference'] and sha(path)==gate['input_npz_sha256']==meta['input_npz_sha256']
            member=f"{rid}/{rid}_Flow_EG.csv"
            info=archive.getinfo(member);data=archive.read(info)
            assert hashlib.sha256(data).hexdigest()==meta['source_members'][member]['sha256']==gate['original_pressure_member_sha256']
            assert zlib.crc32(data)==info.CRC
            native=np.loadtxt(io.BytesIO(data),skiprows=1,ndmin=1)
            with np.load(path,allow_pickle=False) as z:
                pressure=z['x_pressure']; thermal=z['thermal_flow']; y=z['targets']; starts=z['geometric_starts']
                original=z['pressure_valid'] & z['thermal_valid'] & (y>=0)
                assert paired.array_sha(starts[original],'<i8')==ref['paired_starts_sha256']
                assert paired.array_sha(y[original],'i1')==ref['paired_targets_sha256']
                flow,valid1s=reduced_flow(native,pressure[1:],len(thermal)//32,resample,robust95,fir)
                bad=np.r_[0,np.cumsum(~valid1s)]
                triple=original & (bad[starts]==bad[starts+80])
                repeat=paired.predict_pair(predict,pressure,thermal,starts[original])
                assert all(paired.array_sha(scores,'<f4')==ref['probability_sha256'][key] for key,scores in repeat.items())
                keep=triple[original]
                scores={ARMS[0]:repeat['pressure'][keep],ARMS[1]:third_arm(predict,pressure,flow,starts[triple]),ARMS[2]:repeat['thermal'][keep]}
            target=y[triple]
            runs.append((target,scores))
            metrics={s:paired.stats(frozen,target,scores[s]) for s in ARMS}
            records.append({'record_id':rid,'verified_original_probability_hashes':True,'original_known_pair_windows':int(original.sum()),
                            'triple_windows':len(target),'positive_windows':int(target.sum()),'new_pressure_probability_sha256':paired.array_sha(scores[ARMS[1]],'<f4'),
                            'common_window_starts_sha256':paired.array_sha(starts[triple],'<i8'),'common_reference_sha256':paired.array_sha(target,'i1'),'metrics':metrics})
            print(rid,len(target),flush=True)
    labels=np.concatenate([y for y,_ in runs])
    pooled={k:paired.stats(frozen,labels,np.concatenate([s[k] for _,s in runs])) for k in ARMS}
    contrasts={}
    for first,second in [(ARMS[0],ARMS[1]),(ARMS[1],ARMS[2]),(ARMS[0],ARMS[2])]:
        layer=[(y,{'pressure':s[first],'thermal':s[second]}) for y,s in runs]
        estimates=paired.paired_intervals(frozen,layer,5000,27742)
        contrasts[first+'_minus_'+second]={'point':paired.delta(pooled[first],pooled[second]),'paired_cluster_percentile_95':estimates['pressure_minus_thermal']}
    out={'status':'complete','analysis_type':'Post hoc within-record bandwidth sensitivity. Specification fixed before evaluating the reduced-pressure arm.',
         'protocol_sha256':sha(a.protocol),'script_sha256':sha(Path(__file__)),'frozen_checkpoint_sha256':frozen.CHECKPOINT,'frozen_threshold':frozen.THRESHOLD,
         'source_archive_verified_flow_members':len(records),'dedup_gate_sha256':GATE,'paired_main_analysis_sha256':MAIN,
         'fir_coefficients_float64_sha256':paired.array_sha(fir,'<f8'),'all_nights_original_both_arms_replayed_exactly':True,
         'nights':len(records),'main_windows':sum(r['original_known_pair_windows'] for r in records),'common_three_arm_windows':len(labels),
         'common_three_arm_positive':int(labels.sum()),'metrics':pooled,'paired_contrasts':contrasts,'records':records,
         'interpretation':'Changing the nominal sampling rate of pressure cannot reproduce thermistor physiology, device-specific analog filtering, or scoring from pressure.'}
    a.out.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8')

if __name__=='__main__':
    main()

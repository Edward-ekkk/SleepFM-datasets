"""Audit and adapt complete public records; NEVER performs final admission.

The output is quarantine/candidate material. File integrity, native annotation
coverage, CURRENT math and CPU probes are independent of the still-required
cross-cohort duplicate audit and final production-reader/publication gates.
"""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']: os.environ[key]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
import argparse, hashlib, importlib.util, json, math, sys, time, zipfile
import numpy as np


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_name(path.name+'.pending')
    tmp.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');tmp.replace(path)


def build(root, rid, updated, out, cache, expected, model, train):
    import wfdb
    from audit_physionet2018 import audit, sha
    from experiment_ready.remaining_v1.build_sources import resample, finish
    from timebase_window_delivery_v1.inputs import robust95, input_plan
    from timebase_window_current_v1.data import original_binary_targets
    native=audit(root,rid,updated,out/'native_audit')
    for suffix,digest in native['source_file_sha256'].items():
        assert digest==expected['training/'+rid+'/'+rid+suffix], 'OFFICIAL_SOURCE_SHA256_MISMATCH'
    base=root/'training'/rid/rid;head=wfdb.rdheader(str(base));seconds=math.floor(head.sig_len/200);n=seconds*32
    raw=np.memmap(str(base)+'.mat',dtype='<i2',mode='r',offset=24,shape=(head.sig_len,13))
    signals=[];valids=[];channels=[]
    for canonical,name in zip(['Flow','SpO2','Thor','Abdo'],['AIRFLOW','SaO2','CHEST','ABD']):
        i=head.sig_name.index(name);v=(raw[:,i].astype(np.float64)-head.baseline[i])/head.adc_gain[i]
        good=(raw[:,i]!=-32768)&np.isfinite(v)
        if canonical=='SpO2':good&=(v>1)&(v<=100)
        else:good&=raw[:,i]!=32767
        x,g,method=resample(v,good,200,n,oxygen=canonical=='SpO2');signals.append(x);valids.append(g)
        channels.append({'canonical_channel':canonical,'source_channel':name,'native_fs_hz':200,
          'source_unit':head.units[i],'resampling':method,'native_invalid_samples':int((~good).sum())})
    x=np.stack(signals);valid=np.stack(valids)
    events=[json.loads(l) for l in (out/'native_audit'/(rid+'_native_intervals.jsonl')).read_text().splitlines()]
    positive=np.zeros(n,np.uint8)
    with np.load(out/'native_audit'/(rid+'_native_label_masks.npz'),allow_pickle=False) as masks:
        # Any undefined or disagreeing native sample makes its whole second
        # unknown; thus a 5ms export discrepancy cannot disappear on a 32Hz grid.
        known_native=masks['label_known'][:seconds*200].copy()
    for e in events:
        if e['positive']:
            positive[min(n,e['start_sample32']):min(n,e['end_sample32'])]=1
            if e['duration_seconds']<5:
                known_native[e['onset_sample200']:e['end_sample200']]=False
    known=np.repeat(known_native.reshape(seconds,200).all(axis=1),32)
    r={'dataset_id':'PHYSIONET_2018','record_id':rid,'person_group_id':'PHYSIONET_2018:'+rid,
      'required_domain':'adult_MGH_unspecified_airflow_diagnostic_and_CPAP_mixed',
      'source_duration_seconds':head.sig_len/200,'duration_seconds':seconds,
      'discarded_fractional_tail_seconds':head.sig_len/200-seconds,
      'flow_modality':'native AIRFLOW; transducer not independently established',
      'source_url':'https://physionet.org/content/challenge-2018/1.0.0/',
      'license':'Open Data Commons Attribution License v1.0',
      'references':[],'event_clock_ready':False,'manual_sleep_clock_ready':False,
      'manual_sleep_reference_ready':False,'independent_participant_identity_verified':False,
      'whole_night_official_AHI_verified':False,'channels':channels,
      'source_file_sha256':native['source_file_sha256'],
      'source_signal_qc':'WFDB missing sentinel; respiratory positive ADC rail; oxygen percent outside(1,100]; full FIR support; no interpolation',
      'oxygen_lower_bound_is_declared_plausibility_exclusion_not_device_sentinel':True,
      'event_known_scope':'Whole seconds whose 200 native samples have agreeing defined WFDB/MAT stages; exclude sub5s positive intervals; arousal target never used',
      'native_event_clock':'original WFDB sample0,200Hz,half-open intervals; exact ceil projection to32Hz',
      'treatment_timeline_available':False,'official_arousal_target_used_as_apnea_truth':False}
    r=finish(out,cache,r,x,valid,positive,known,'manual_WFDB_resp_events_stage_coverage_v1',events)
    r['protocol']='physionet2018_candidate_window_v1'
    assert r['four_channel_ready'] and r['references'][0]['supervised_windows']>0, 'NO_USABLE_FOUR_CHANNEL_SUPERVISED_WINDOWS'
    # Independent comparison to the actual unchanged CURRENT source functions.
    joint=valid.all(axis=0)&np.isfinite(x).all(axis=0);stat=joint.copy();stat[:900*32]=False;stat[-900*32:]=False
    mean,std=np.asarray([robust95(x[k,stat]) if k!=1 else (0,1) for k in range(4)]).T
    actual=((x.astype(np.float64)-mean[:,None])/std[:,None]).astype(np.float32)
    actual[1]=np.clip(x[1].astype(np.float64)/100,0,1).astype(np.float32);actual[~valid]=np.nan
    dataset=out.parents[1]
    with np.load(dataset/r['signal_path'],allow_pickle=False) as z:np.testing.assert_array_equal(z['x'],actual)
    starts,_=input_plan(seconds,n-1800*32,joint[900*32:-900*32])
    with np.load(dataset/r['plan_path'],allow_pickle=False) as z:
        np.testing.assert_array_equal(z['input_starts_seconds'],starts)
        target=original_binary_targets(positive[900*32:-900*32],starts)
        left=(starts+40)*32;prefix=np.r_[0,np.cumsum(~known,dtype=np.int64)]
        center_known=prefix[left+320]==prefix[left];target[~center_known]=-1
        np.testing.assert_array_equal(z['v0_respiratory_target'],target)
        np.testing.assert_array_equal(z['v0_center_event_all_known'],center_known)
        assert (z['v0_center_manual_sleep_1s']==-1).all()
    import torch
    indices={0,len(starts)//2,len(starts)-1}
    for c in [0,1]:
        ix=np.flatnonzero(target==c)
        if len(ix):indices.add(int(ix[0]))
    indices=sorted(indices);xx=np.stack([actual[:,starts[i]*32:(starts[i]+80)*32] for i in indices])
    assert xx.dtype==np.float32 and xx.shape[1:]==(4,2560) and np.isfinite(xx).all()
    yy=target[indices];loss=None
    with torch.inference_mode():
        logits=model(torch.from_numpy(xx))['main_logits'];assert torch.isfinite(logits).all()
        selected=yy>=0
        if selected.any():
            loss=float(train.focal(logits[selected],torch.tensor(yy[selected],dtype=torch.int64),torch.ones(2)))
            assert math.isfinite(loss)
    proof={'status':'CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED','record_id':rid,
      'all_normalized_samples_equal_actual_CURRENT':True,'all_starts_equal_actual_CURRENT':True,
      'all_targets_equal_actual_CURRENT':True,'input_windows_checked':len(starts),'supervised_windows_checked':int((target>=0).sum()),
      'unknown_windows_excluded_from_loss':int((target<0).sum()),'CPU_windows_forwarded':len(indices),'CPU_focal_loss':loss,
      'parameters':sum(v.numel() for v in model.parameters()),'GPU_used':False,'training_performed':False,'checkpoint_loaded':False,
      'production_reader_after_admission_checked':False,'cross_dataset_waveform_dedup_complete':False,'experiment_ready':False}
    return {'record_id':rid,'status':proof['status'],'native_audit':native,'record':r,'CURRENT_proof':proof,'experiment_ready':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['root','output','reference-code','wfdb-site-packages']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--limit',type=int,default=3);p.add_argument('--watch',action='store_true');a=p.parse_args()
    assert 1<=a.limit<=994
    out=a.output.resolve();assert 'experiment_ready' not in out.parts;out.mkdir(parents=True,exist_ok=True)
    reference=a.reference_code.resolve();sys.path[:0]=[str(a.wfdb_site_packages),str(reference/'dataset'),str(reference/'baseline_reproduction')]
    from audit_physionet2018 import sha
    # All reused CURRENT and published adapter files are bound to this snapshot.
    code=json.loads((reference/'SHA256.json').read_text())
    for name,digest in code.items():assert sha(reference/name)==digest,'REFERENCE_CODE_CHANGED'
    import torch
    from timebase_window_current_v1 import train
    torch.set_num_threads(1);torch.manual_seed(42)
    spec=importlib.util.spec_from_file_location('event2000_probe_config',reference/'timebase/context_model.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    model=train.build({'model':dict(module.MODEL_CONFIG)},torch.device('cpu')).eval()
    assert sum(v.numel() for v in model.parameters())==84082
    root=a.root.resolve();expected={l.split(maxsplit=1)[1].lstrip('*'):l.split()[0] for l in (root/'SHA256SUMS.txt').read_text().splitlines()}
    assert sha(root/'new-arousals.zip')==expected['new-arousals.zip']
    selected=[r.split('/')[-1] for r in (root/'RECORDS').read_text().splitlines() if r.startswith('training/')][:a.limit]
    version={'builder':sha(Path(__file__)),'native_auditor':sha(Path(__file__).with_name('audit_physionet2018.py')),
      'reference_code':code,'torch':torch.__version__,'numpy':np.__version__,'python':sys.version}
    dump(out/'build_code_proof.json',version);results={}
    with zipfile.ZipFile(root/'new-arousals.zip') as updated:
        while True:
            for rid in selected:
                if rid in results:continue
                base=root/'training'/rid/rid
                if not all(Path(str(base)+s).is_file() for s in ['.hea','.mat','.arousal','-arousal.mat']):continue
                receipt=out/'record_receipts'/(rid+'.json')
                if receipt.exists():
                    old=json.loads(receipt.read_text())
                    if old.get('build_code_proof')==version:results[rid]=old;continue
                try:r=build(root,rid,updated,out,out.parents[2]/'native_cache',expected,model,train)
                except Exception as e:
                    import traceback
                    traceback.print_exc();r={'record_id':rid,'status':'HOLD','error':type(e).__name__+': '+str(e),'experiment_ready':False}
                r['build_code_proof']=version;dump(receipt,r);results[rid]=r
                print(json.dumps({k:v for k,v in r.items() if k in ['record_id','status','error']}),flush=True)
                dump(out/'build_progress.json',{'status':'RUNNING','selected':len(selected),'processed':len(results),
                  'candidate_math_CPU_pass':sum(v['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' for v in results.values()),
                  'held':sum(v['status']=='HOLD' for v in results.values()),'experiment_ready':False})
            if len(results)==len(selected) or not a.watch:break
            time.sleep(15)
    dump(out/'build_summary.json',{'status':'CANDIDATES_REVIEWED_NOT_ADMITTED','selected':len(selected),'processed':len(results),
      'candidate_math_CPU_pass':sum(v['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' for v in results.values()),
      'held':sum(v['status']=='HOLD' for v in results.values()),'missing':len(selected)-len(results),'experiment_ready':False})


if __name__=='__main__':main()

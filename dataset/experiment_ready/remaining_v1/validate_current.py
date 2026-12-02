"""All-window CURRENT math comparison and final production-reader CPU probes."""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
import argparse,importlib.util,json,sys
from decimal import Decimal,ROUND_CEILING
from pathlib import Path
from unittest.mock import patch


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project-root',type=Path,required=True);p.add_argument('--acquisition-root',type=Path,required=True)
    p.add_argument('--phase',choices=['math','cpu'],required=True);a=p.parse_args();folder=Path(__file__).resolve().parent;root=folder.parents[1]
    project=a.project_root.resolve();acq=a.acquisition_root.resolve()
    sys.path[:0]=[str(acq/'scripts/compatibility_py311_deps'),str(project/'baseline_reproduction'),str(root)]
    import numpy as np
    from experiment_ready.common import rows,sha
    from experiment_ready.remaining_v1.reader import RemainingWindowDataset
    from timebase_window_delivery_v1.inputs import robust95,input_plan
    from timebase_window_current_v1.data import original_binary_targets
    source=rows(folder/'source_records.jsonl')
    code=['baseline_reproduction/timebase_window_current_v1/data.py','baseline_reproduction/timebase_window_current_v1/train.py',
          'baseline_reproduction/timebase_window_current_v1/vendor_timebase.py','baseline_reproduction/timebase_window_delivery_v1/inputs.py','timebase/context_model.py']
    proof={'status':'RUNNING','records':[],'current_source_sha256':{f:sha(project/f) for f in code},
      'adapter_source_sha256':{f:sha(folder/f) for f in ['build_sources.py','reader.py','validate_current.py']},
      'source_records_sha256':sha(folder/'source_records.jsonl'),'GPU_used':False,'training_performed':False,'checkpoint_loaded':False,
      'optimizer_created':False,'existing_split_changed':False,'source_labels_upgraded_in_resolution':False}
    if a.phase=='math':
        private=rows(acq/'qc/remaining_v1/source_records.local.jsonl')
        assert len(private)==len(source)==90
        for r in private:
            assert sha(r['native_cache_path'])==r['native_cache_sha256']
            raw=np.load(r['native_cache_path'],allow_pickle=False);valid=np.load(Path(r['native_cache_path']).with_suffix('.valid.npy'),allow_pickle=False)
            joint=valid.all(axis=0)&np.isfinite(raw).all(axis=0);stat=joint.copy();stat[:900*32]=False;stat[-900*32:]=False
            mean,std=np.asarray([robust95(raw[k,stat]) if k!=1 else (0,1) for k in range(4)]).T
            expected=((raw.astype(np.float64)-mean[:,None])/std[:,None]).astype(np.float32)
            expected[1]=np.clip(raw[1].astype(np.float64)/100,0,1).astype(np.float32);expected[~valid]=np.nan
            assert sha(root/r['signal_path'])==r['signal_sha256'] and sha(root/r['plan_path'])==r['plan_sha256']
            with np.load(root/r['signal_path'],allow_pickle=False) as z:
                np.testing.assert_array_equal(z['x'],expected);np.testing.assert_array_equal(z['signal_valid_1s'],joint.reshape(-1,32).all(axis=1))
            starts,_=input_plan(r['duration_seconds'],raw.shape[1]-1800*32,joint[900*32:-900*32]);refs=[]
            with np.load(root/r['plan_path'],allow_pickle=False) as z:
                np.testing.assert_array_equal(starts,z['input_starts_seconds'])
                if r['references']:
                    assert sha(root/r['source_intervals_path'])==r['source_intervals_sha256'];events=rows(root/r['source_intervals_path'])
                    positive=np.zeros(raw.shape[1],np.uint8);known=np.ones(raw.shape[1],bool) if r['dataset_id']=='OSASUD' else np.zeros(raw.shape[1],bool)
                    if r['dataset_id']=='neonatal_robin':
                        off=next(e['start_sample32'] for e in events if e['native_type']=='ANALYSIS-START');on=next(e['start_sample32'] for e in events if e['native_type']=='ANALYSIS-STOP');known[off:on]=True
                    for event in events:
                        left,right=event['start_sample32'],event['end_sample32']
                        if 'onset_decimal_seconds' in event:
                            t=Decimal(event['onset_decimal_seconds']);duration=Decimal(event['duration_decimal_seconds'])
                            assert left==int((t*32).to_integral_value(rounding=ROUND_CEILING)) and right==int(((t+duration)*32).to_integral_value(rounding=ROUND_CEILING))
                            assert event['shorter_than_current_five_seconds']==bool(event['positive'] and duration<5)
                        if event['positive']:positive[left:right]=1
                        if event['native_type'] in ['ACTIVITY-MOVE','SIGNAL-ARTIFACT','SIGNAL-QUALITY-LOW'] or event.get('shorter_than_current_five_seconds'):known[left:right]=False
                    target=original_binary_targets(positive[900*32:-900*32],starts)
                    expected_known=np.array([known[(s+40)*32:(s+50)*32].all() for s in starts],bool);target[~expected_known]=-1
                    np.testing.assert_array_equal(z['v0_respiratory_target'],target);np.testing.assert_array_equal(z['v0_center_event_all_known'],expected_known)
                    assert (z['v0_center_manual_sleep_1s']==-1).all() and not z['v0_center_manual_sleep_known'].any()
                    refs.append({'reference':r['references'][0]['reference'],'all_targets_equal_actual_CURRENT':True,'known_centers':int(expected_known.sum()),'unknown_centers':int((~expected_known).sum()),'all_sleep_targets_unknown':True})
            proof['records'].append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'input_windows':len(starts),
              'all_normalized_samples_equal_actual_CURRENT':True,'all_input_starts_equal_actual_CURRENT':True,'reference_checks':refs})
            if len(proof['records'])%10==0:print('MATH',len(proof['records']),flush=True)
        proof.update(status='PASS',records_checked=len(proof['records']),input_windows_checked=sum(r['input_windows'] for r in proof['records']),
          reference_views_checked=sum(len(r['reference_checks']) for r in proof['records']),supervised_windows_checked=sum(v['known_centers'] for r in proof['records'] for v in r['reference_checks']))
    else:
        import torch
        from torch.utils.data import Subset
        from timebase_window_current_v1 import train
        torch.set_num_threads(1);torch.manual_seed(42)
        spec=importlib.util.spec_from_file_location('remaining_probe_config',project/'timebase/context_model.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        model=train.build({'model':dict(module.MODEL_CONFIG)},torch.device('cpu')).eval();parameters=sum(v.numel() for v in model.parameters());assert parameters==84082
        proof.update(parameters=parameters,python=sys.version,numpy=np.__version__,torch=torch.__version__,admission_sha256=sha(folder/'admission.json'),
          model_initialization='Fresh seed42 CPU instance; transport verification, not model accuracy or calibration')
        def reject(fn,message):
            try:fn()
            except ValueError as e:assert message in str(e),(message,str(e));return
            raise AssertionError('EXPECTED_REJECTION:'+message)
        admitted=rows(folder/'inference_registry.jsonl')
        for dataset in sorted({r['dataset_id'] for r in admitted}):
            selected=[r for r in admitted if r['dataset_id']==dataset];domain=selected[0]['required_domain'];people=list(dict.fromkeys(r['person_group_id'] for r in selected))
            ds=RemainingWindowDataset(folder/'inference_registry.jsonl',dataset_id=dataset,person_ids=people,mode='inference',domain=domain)
            for i,r in enumerate(ds.records):
                ii=[ds.offsets[i],ds.offsets[i+1]-1]
                with torch.inference_mode():assert torch.isfinite(model(torch.from_numpy(np.stack([ds[j] for j in ii])))['main_logits']).all()
                item={'dataset_id':dataset,'record_id':r['record_id'],'inference_windows_forwarded':2,'supervised_windows_forwarded':0}
                if r['event_training_ready']:
                    ref=r['references'][0]['reference'];data=RemainingWindowDataset(folder/'registry.jsonl',dataset_id=dataset,person_ids=[r['person_group_id']],mode='supervised',domain=domain,reference=ref)
                    labels=data.targets[0];indices={0,len(labels)//2,len(labels)-1};indices.update(int(np.flatnonzero(labels==c)[0]) for c in [0,1] if (labels==c).any());indices=sorted(indices)
                    subset=Subset(data,indices);actual,prob=train.predict_dataset(model,subset,{'workers':0,'batch_size':8},torch.device('cpu'))
                    np.testing.assert_array_equal(actual,labels[indices]);assert np.isfinite(prob).all()
                    with torch.inference_mode():
                        x,y=next(iter(train.loader(subset,{'workers':0,'batch_size':8})));assert x.dtype==torch.float32 and x.shape[1:]==(4,2560) and y.dtype==torch.int64
                        loss=train.focal(model(x)['main_logits'],y,torch.ones(2));assert torch.isfinite(loss)
                    item.update(supervised_windows_forwarded=len(indices),reference=ref,focal_loss=float(loss));data.close()
                proof['records'].append(item)
            one=ds.records[0];opts=dict(dataset_id=dataset,person_ids=[one['person_group_id']],mode='inference')
            reject(lambda:RemainingWindowDataset(folder/'inference_registry.jsonl',**opts,domain='wrong_domain'),'EXPLICIT_COHORT_DOMAIN_REQUIRED')
            reject(lambda:ds.manual_sleep_coverage(one['record_id'],reference='none'),'MANUAL_SLEEP_CLOCK_OR_ADMISSION_ON_HOLD')
            ds.close();print('CPU',dataset,len(selected),flush=True)
        for r in rows(folder/'all_records.jsonl'):
            if not r['inference_ready']:
                reject(lambda:RemainingWindowDataset(folder/'all_records.jsonl',dataset_id=r['dataset_id'],person_ids=[r['person_group_id']],mode='inference',domain=r['required_domain']),'INFERENCE_ON_HOLD')
            elif not r['event_training_ready']:
                reject(lambda:RemainingWindowDataset(folder/'all_records.jsonl',dataset_id=r['dataset_id'],person_ids=[r['person_group_id']],mode='supervised',domain=r['required_domain']),'SUPERVISION_CLOCK_OR_ADMISSION_ON_HOLD')
        load=np.load
        class Guard:
            def __init__(self,*args,**kwargs):self.z=load(*args,**kwargs)
            def __enter__(self):return self
            def __exit__(self,*args):self.z.close()
            def __getitem__(self,k):
                assert k in ['input_starts_seconds','x','signal_valid_1s'],'INFERENCE_READ_LABEL:'+k
                return self.z[k]
        with patch('numpy.load',Guard):
            for dsid in sorted({r['dataset_id'] for r in admitted}):
                r=next(r for r in admitted if r['dataset_id']==dsid)
                data=RemainingWindowDataset(folder/'inference_registry.jsonl',dataset_id=dsid,person_ids=[r['person_group_id']],mode='inference',domain=r['required_domain']);data[0];data[len(data)-1];data.close()
        proof.update(status='PASS',records_checked=len(proof['records']),actual_inference_label_guard_passed=True,all_domain_gates_tested=True,all_manual_sleep_calls_rejected=True,
          inference_windows_forwarded=sum(r['inference_windows_forwarded'] for r in proof['records']),supervised_windows_forwarded=sum(r['supervised_windows_forwarded'] for r in proof['records']))
    path=folder/'evidence'/('actual_current_'+a.phase+'_validation.json');path.write_text(json.dumps(proof,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in proof.items() if k in ['status','records_checked','input_windows_checked','supervised_windows_checked','parameters','inference_windows_forwarded','supervised_windows_forwarded']}))


if __name__=='__main__':main()

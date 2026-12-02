"""Compare all plans to the project's actual CURRENT functions and probe its CPU model.

No training, checkpoint, optimizer, split creation, or protected outcome reads.
Math phase needs the private acquisition cache; CPU phase uses public payloads.
"""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
import argparse
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-root',type=Path,required=True);p.add_argument('--acquisition-root',type=Path,required=True)
    p.add_argument('--phase',choices=['math','cpu'],required=True);a=p.parse_args()
    project=a.project_root.resolve();acq=a.acquisition_root.resolve();folder=Path(__file__).resolve().parent;root=folder.parents[1]
    deps=acq/'scripts/compatibility_py311_deps'
    sys.path[:0]=[str(deps),str(project/'baseline_reproduction'),str(root)]
    import numpy as np
    from experiment_ready.common import rows,sha
    from experiment_ready.additional_v1.reader import AdditionalWindowDataset
    from timebase_window_current_v1.data import original_binary_targets
    from timebase_window_delivery_v1.inputs import input_plan,robust95
    files=['baseline_reproduction/timebase_window_current_v1/data.py','baseline_reproduction/timebase_window_current_v1/train.py',
           'baseline_reproduction/timebase_window_current_v1/vendor_timebase.py','baseline_reproduction/timebase_window_delivery_v1/inputs.py','timebase/context_model.py']
    proof={'status':'RUNNING','current_source_sha256':{f:sha(project/f) for f in files},
           'adapter_source_sha256':{f:sha(folder/f) for f in ['build_sources.py','reader.py','validate_current.py']},
           'source_records_sha256':sha(folder/'source_records.jsonl'),'records':[],
           'training_performed':False,'optimizer_created':False,'checkpoint_loaded':False,'GPU_used':False,'existing_split_changed':False}
    if a.phase=='math':
        exact={(r['record_id'],r['reference']):r['rows'] for r in rows(folder/'evidence/psg_exact_intervals.jsonl')}
        for r in rows(acq/'qc/additional_v1/source_records.local.jsonl'):
            assert sha(r['native_cache_path'])==r['native_cache_sha256']
            native=np.load(r['native_cache_path'],allow_pickle=False)
            valid=np.load(Path(r['native_cache_path']).with_suffix('.valid.npy'),allow_pickle=False)
            joint=valid.all(axis=0)&np.isfinite(native).all(axis=0)
            stat=joint.copy();stat[:900*32]=False;stat[-900*32:]=False
            moments=[robust95(native[k,stat]) if k!=1 else (0.,1.) for k in range(4)]
            mean,std=np.asarray(moments,np.float64).T
            expected=((native.astype(np.float64)-mean[:,None])/std[:,None]).astype(np.float32)
            expected[1]=np.clip(native[1].astype(np.float64)/100,0,1).astype(np.float32);expected[~valid]=np.nan
            assert sha(root/r['signal_path'])==r['signal_sha256'] and sha(root/r['plan_path'])==r['plan_sha256']
            with np.load(root/r['signal_path'],allow_pickle=False) as z:
                np.testing.assert_array_equal(z['x'],expected)
                np.testing.assert_array_equal(z['signal_valid_1s'],joint.reshape(-1,32).all(axis=1))
            starts,_=input_plan(r['duration_seconds'],native.shape[1]-1800*32,joint[900*32:-900*32])
            checks=[]
            with np.load(root/r['plan_path'],allow_pickle=False) as z:
                np.testing.assert_array_equal(z['input_starts_seconds'],starts)
                for ref in r['references']:
                    positive=np.zeros(native.shape[1],np.uint8);sleep=np.full(native.shape[1],-1,np.int8)
                    off=on=None
                    for event in exact[(r['record_id'],ref['reference'])]:
                        left,right=event['start_sample32'],event['end_sample32'];label=event['label']
                        if label=='Lights off':off=left
                        elif label=='Lights on':on=left
                        elif label in ['Sleep stage W','Sleep stage N1','Sleep stage N2','Sleep stage N3','Sleep stage R','Sleep stage ?','Sleep stage M']:
                            sleep[left:right]=0 if label=='Sleep stage W' else -1 if label in ['Sleep stage ?','Sleep stage M'] else 1
                        elif label.lower() in ['apnea','hypopnea','obstructive apnea','central apnea','mixed apnea','central hypopnea','obstructive hypopnea']:positive[left:right]=1
                        else:raise AssertionError('UNKNOWN_EXACT_REFERENCE_LABEL:'+label)
                    assert off is not None and on is not None
                    target=original_binary_targets(positive[900*32:-900*32],starts)
                    known=np.array([bool((s+40)*32>=off and (s+50)*32<=on and (sleep[(s+40)*32:(s+50)*32]==1).all()) for s in starts])
                    target[~known]=-1;prefix=ref['array_prefix']
                    np.testing.assert_array_equal(target,z[prefix+'respiratory_target']);np.testing.assert_array_equal(known,z[prefix+'center_event_all_known'])
                    second=sleep.reshape(-1,32)
                    manual=np.where((second>=0).all(axis=1)&(second==second[:,:1]).all(axis=1),second[:,0],-1).astype(np.int8)
                    for t in range(len(manual)):
                        if t*32<off or (t+1)*32>on:manual[t]=-1
                    centers=manual[starts[:,None]+40+np.arange(10)]
                    np.testing.assert_array_equal(centers,z[prefix+'center_manual_sleep_1s'])
                    np.testing.assert_array_equal(centers>=0,z[prefix+'center_manual_sleep_known'])
                    checks.append({'reference':ref['reference'],'all_window_targets_exact':True,'known_centers':int(known.sum()),'unknown_centers':int((~known).sum())})
            proof['records'].append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'input_windows':len(starts),
                  'all_normalized_samples_equal_actual_CURRENT':True,'all_input_starts_equal_actual_CURRENT':True,'reference_checks':checks})
            if len(proof['records'])%10==0:print('MATH',len(proof['records']),flush=True)
        proof.update(status='PASS',records_checked=len(proof['records']),input_windows_checked=sum(r['input_windows'] for r in proof['records']),
                     reference_views_checked=sum(len(r['reference_checks']) for r in proof['records']),
                     target_view_windows_checked=sum(r['input_windows']*len(r['reference_checks']) for r in proof['records']))
    else:
        import torch
        from torch.utils.data import Subset
        from timebase_window_current_v1 import train
        torch.set_num_threads(1);torch.manual_seed(42)
        spec=importlib.util.spec_from_file_location('additional_probe_config',project/'timebase/context_model.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        model=train.build({'model':dict(module.MODEL_CONFIG)},torch.device('cpu')).eval()
        proof.update(python=sys.version,numpy=np.__version__,torch=torch.__version__,parameters=sum(v.numel() for v in model.parameters()),
                     model_initialization='Fresh seed42, software transport only; no performance or calibrated predictions',
                     admission_sha256=sha(folder/'admission.json'))
        assert proof['parameters']==84082
        for dataset in ['respiration_insomnia','PSG_IPA']:
            selected=[r for r in rows(folder/'inference_registry.jsonl') if r['dataset_id']==dataset]
            if not selected:continue
            data=AdditionalWindowDataset(folder/'inference_registry.jsonl',dataset_id=dataset,person_ids=[r['person_group_id'] for r in selected],mode='inference',allow_pressure_flow=True)
            for i,r in enumerate(data.records):
                ids=[data.offsets[i],data.offsets[i+1]-1]
                with torch.inference_mode():assert torch.isfinite(model(torch.from_numpy(np.stack([data[j] for j in ids])))['main_logits']).all()
                item={'dataset_id':dataset,'record_id':r['record_id'],'inference_windows_forwarded':len(ids),'reference_probes':[]}
                if r['event_training_ready']:
                    for ref in r['references']:
                        if not ref['can_supervise_after_admission'] or not ref['supervised_windows']:continue
                        ds=AdditionalWindowDataset(folder/'registry.jsonl',dataset_id=dataset,person_ids=[r['person_group_id']],mode='supervised',reference=ref['reference'],allow_pressure_flow=True)
                        labels=ds.targets[0];ii={0,len(labels)//2,len(labels)-1}
                        ii.update(int(np.flatnonzero(labels==c)[0]) for c in [0,1] if (labels==c).any())
                        ii=sorted(ii);subset=Subset(ds,ii);y,prob=train.predict_dataset(model,subset,{'workers':0,'batch_size':8},torch.device('cpu'))
                        np.testing.assert_array_equal(y,labels[ii]);assert np.isfinite(prob).all()
                        with torch.inference_mode():
                            x,yy=next(iter(train.loader(subset,{'workers':0,'batch_size':8})))
                            assert x.dtype==torch.float32 and x.shape[1:]==(4,2560) and yy.dtype==torch.int64
                            # Constant finite unit weights verify focal transport when a single record has only one class.
                            loss=train.focal(model(x)['main_logits'],yy,torch.ones(2));assert torch.isfinite(loss)
                        manual=ds.manual_sleep_coverage(r['record_id'],reference=ref['reference'])
                        item['reference_probes'].append({'reference':ref['reference'],'supervised_windows_forwarded':len(ii),'focal_loss':float(loss),'manual_unknown_seconds':manual['unknown_seconds']})
                        ds.close()
                proof['records'].append(item)
                if len(proof['records'])%10==0:print('CPU',len(proof['records']),flush=True)
            data.close()
        def reject(fn,message):
            try:fn()
            except ValueError as e:assert message in str(e);return
            raise AssertionError('MISSING_REJECTION:'+message)
        # Actual admitted records, without forging admission evidence.
        psg=next((r for r in rows(folder/'registry.jsonl') if r['task']=='Resp_events'),None)
        insomnia=next((r for r in rows(folder/'inference_registry.jsonl') if r['dataset_id']=='respiration_insomnia'),None)
        if psg:
            opts=dict(dataset_id='PSG_IPA',person_ids=[psg['person_group_id']],mode='supervised')
            reject(lambda:AdditionalWindowDataset(folder/'registry.jsonl',**opts,reference='manual:1'),'EXPLICIT_PRESSURE_FLOW_DOMAIN_REQUIRED')
            reject(lambda:AdditionalWindowDataset(folder/'registry.jsonl',**opts,allow_pressure_flow=True),'EXPLICIT_PSG_REFERENCE_REQUIRED')
            reject(lambda:AdditionalWindowDataset(folder/'registry.jsonl',**opts,reference='auto:0',allow_pressure_flow=True),'AUTOMATIC_PREFILL_IS_NOT_GOLD')
        if insomnia:
            opts=dict(dataset_id='respiration_insomnia',person_ids=[insomnia['person_group_id']])
            reject(lambda:AdditionalWindowDataset(folder/'all_records.jsonl',**opts,mode='supervised'),'SUPERVISION_CLOCK_OR_ADMISSION_ON_HOLD')
            d=AdditionalWindowDataset(folder/'inference_registry.jsonl',**opts,mode='inference')
            reject(lambda:d.manual_sleep_coverage(insomnia['record_id'],reference='manual:1'),'MANUAL_SLEEP_CLOCK_OR_ADMISSION_ON_HOLD');d.close()
        original=np.load
        class Guard:
            def __init__(self,*args,**kwargs):self.z=original(*args,**kwargs)
            def __enter__(self):return self
            def __exit__(self,*args):self.z.close()
            def __getitem__(self,key):
                assert key in ['input_starts_seconds','x','signal_valid_1s'],'INFERENCE_READ_LABEL:'+key
                return self.z[key]
        with patch('numpy.load',Guard):
            for r in [p for p in [psg,insomnia] if p is not None]:
                d=AdditionalWindowDataset(folder/'inference_registry.jsonl',dataset_id=r['dataset_id'],person_ids=[r['person_group_id']],mode='inference',allow_pressure_flow=True)
                d[0];d[len(d)-1];d.close()
        proof.update(status='PASS',records_checked=len(proof['records']),actual_inference_label_guard_passed=True,
                     explicit_reference_and_pressure_gate_tested=psg is not None,unanchored_insomnia_supervision_rejected=insomnia is not None,
                     inference_windows_forwarded=sum(r['inference_windows_forwarded'] for r in proof['records']),
                     supervised_reference_windows_forwarded=sum(c['supervised_windows_forwarded'] for r in proof['records'] for c in r['reference_probes']))
    path=folder/'evidence'/('actual_current_'+a.phase+'_validation.json')
    path.write_text(json.dumps(proof,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in proof.items() if k in ['status','records_checked','input_windows_checked','reference_views_checked','parameters','inference_windows_forwarded','supervised_reference_windows_forwarded']}))


if __name__=='__main__':main()

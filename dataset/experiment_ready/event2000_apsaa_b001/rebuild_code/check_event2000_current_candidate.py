"""Actual CURRENT math/CPU checks, without claiming final-reader admission."""
from pathlib import Path
import hashlib,importlib.util,json,math,sys
import numpy as np


def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()


def load_model(reference):
    sys.path.insert(0,str(reference/'baseline_reproduction'))
    code=json.loads((reference/'SHA256.json').read_text())
    for name,digest in code.items():assert sha(reference/name)==digest,'FROZEN_REFERENCE_CODE_CHANGED'
    import torch
    from timebase_window_current_v1 import train
    torch.set_num_threads(1);torch.manual_seed(42)
    spec=importlib.util.spec_from_file_location('event2000_psgaudio_config',reference/'timebase/context_model.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    model=train.build({'model':dict(module.MODEL_CONFIG)},torch.device('cpu')).eval()
    assert sum(v.numel() for v in model.parameters())==84082
    return model,train,code


def check(root,r,x,valid,positive,known,model,train):
    from timebase_window_delivery_v1.inputs import robust95,input_plan
    from timebase_window_current_v1.data import original_binary_targets
    import torch
    assert x.dtype==np.float32 and x.shape==valid.shape and x.shape[0]==4 and valid.dtype==bool
    assert positive.shape==known.shape==(x.shape[1],) and known.dtype==bool
    joint=valid.all(axis=0)&np.isfinite(x).all(axis=0);stat=joint.copy();stat[:28800]=False;stat[-28800:]=False
    mean,std=np.asarray([robust95(x[k,stat]) if k!=1 else (0,1) for k in range(4)]).T
    expected=((x.astype(np.float64)-mean[:,None])/std[:,None]).astype(np.float32)
    expected[1]=np.clip(x[1].astype(np.float64)/100,0,1).astype(np.float32);expected[~valid]=np.nan
    assert sha(root/r['signal_path'])==r['signal_sha256'] and sha(root/r['plan_path'])==r['plan_sha256']
    with np.load(root/r['signal_path'],allow_pickle=False) as z:np.testing.assert_array_equal(z['x'],expected)
    starts,_=input_plan(r['duration_seconds'],x.shape[1]-57600,joint[28800:-28800])
    with np.load(root/r['plan_path'],allow_pickle=False) as z:
        np.testing.assert_array_equal(z['input_starts_seconds'],starts)
        target=original_binary_targets(positive[28800:-28800],starts)
        left=(starts+40)*32;prefix=np.r_[0,np.cumsum(~known,dtype=np.int64)]
        # Match the conservative whole-second source coverage, independently.
        known1=known.reshape(-1,32).all(axis=1)
        complete=known1[starts[:,None]+40+np.arange(10)].all(axis=1)&(prefix[left+320]==prefix[left])
        target[~complete]=-1
        np.testing.assert_array_equal(z['v0_respiratory_target'],target)
        np.testing.assert_array_equal(z['v0_center_event_all_known'],complete)
        assert (z['v0_center_manual_sleep_1s']==-1).all()
    ids={0,len(starts)//2,len(starts)-1}
    for c in [0,1]:
        available=np.flatnonzero(target==c)
        if len(available):ids.add(int(available[0]))
    ids=sorted(ids);batch=np.stack([expected[:,starts[i]*32:(starts[i]+80)*32] for i in ids]);labels=target[ids]
    assert batch.dtype==np.float32 and batch.shape[1:]==(4,2560) and np.isfinite(batch).all()
    loss=None
    with torch.inference_mode():
        logits=model(torch.from_numpy(batch))['main_logits'];assert torch.isfinite(logits).all()
        eligible=labels>=0
        if eligible.any():
            loss=float(train.focal(logits[eligible],torch.tensor(labels[eligible],dtype=torch.int64),torch.ones(2)));assert math.isfinite(loss)
    return {'status':'CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED','all_normalized_samples_equal_actual_CURRENT':True,
      'all_input_starts_equal_actual_CURRENT':True,'all_targets_equal_actual_CURRENT':True,
      'input_windows_checked':len(starts),'supervised_windows_checked':int((target>=0).sum()),
      'unknown_windows_excluded_from_loss':int((target<0).sum()),'CPU_windows_forwarded':len(ids),'CPU_focal_loss':loss,
      'parameters':84082,'training_performed':False,'checkpoint_loaded':False,'GPU_used':False,
      'production_reader_after_admission_checked':False,'cross_dataset_waveform_dedup_complete':False,'experiment_ready':False}

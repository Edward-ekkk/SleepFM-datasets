"""Train-only execution admission; no evaluation labels or weight transfer."""
from pathlib import Path
import time
import numpy as np
import torch
from torch.utils.data import default_collate
from .runtime import read,write,sha,now,check_run,atomic_torch
from .data import AllWindows
from .model import build_model
from .train import configure,losses,class_weights


def verify(run, gpu=False):
    run=Path(run)
    config,manifest,identity=check_run(run)
    configure(42)
    if gpu and not torch.cuda.is_available():
        raise ValueError('GPU_ADMISSION_REQUIRES_REGISTERED_GPU')
    device=torch.device('cuda:0' if gpu else 'cpu')
    ds=AllWindows(manifest['rows'])
    rng=np.random.default_rng(20261114)
    ids=rng.choice(len(ds),min(len(ds),64 if gpu else 8),replace=False).tolist()
    samples=ds.__getitems__(ids) if hasattr(ds,'__getitems__') else [ds[i] for i in ids]
    batch={k:v.to(device) for k,v in default_collate(samples).items()}
    model=build_model(config['variant']).to(device)
    weights=class_weights(ds.class_counts,device)
    model.eval()
    with torch.no_grad():
        all_logits=model(batch['x'])
        one_logits=model(batch['x'][:1])
        error=max(float((all_logits[name][:1]-one_logits[name]).abs().max())
                  for name in ('anchor_logits','event_logits','sleep_logits'))
    if error>2e-4:
        raise ValueError('GPU_BATCH_INVARIANCE_FAILED')
    model.train()
    optimizer=torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),lr=.001,weight_decay=.0012)
    initial={name:p.detach().clone() for name,p in model.named_parameters() if p.requires_grad}
    train_losses=[]
    began=time.monotonic()
    for step in range(12 if gpu else 3):
        optimizer.zero_grad(set_to_none=True)
        value,_=losses(model(batch['x']),batch,weights)
        value.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),5.,error_if_nonfinite=True)
        optimizer.step()
        train_losses.append(float(value.detach()))
    changed=[name for name,p in model.named_parameters() if name in initial and not torch.equal(p,initial[name])]
    if not changed:
        raise ValueError('TRAINING_DID_NOT_UPDATE_PARAMETERS')
    if gpu and np.mean(train_losses[-3:])>=np.mean(train_losses[:3]):
        raise ValueError('TRAIN_ONLY_FIXED_BATCH_LEARNING_CHECK_FAILED')
    model.eval()
    target=run/'admission'/('gpu_probe.pt' if gpu else 'cpu_probe.pt')
    atomic_torch(target,dict(model=model.state_dict()))
    other=build_model(config['variant']).to(device)
    other.load_state_dict(torch.load(target,map_location='cpu',weights_only=False)['model'])
    other.eval()
    with torch.no_grad():
        a,b=model(batch['x'][:2]),other(batch['x'][:2])
        if not all(torch.equal(a[name],b[name]) for name in ('anchor_logits','event_logits','sleep_logits')):
            raise ValueError('CHECKPOINT_RELOAD_PREDICTION_CHANGED')
    report=dict(status='PASSED',time=now(),identity=identity,variant=config['variant'],GPU_used=gpu,
                train_windows=len(ds),train_class_counts=ds.class_counts,train_only_probe_indices=ids,
                training_loss=train_losses,batch_invariance_max_abs=error,checkpoint_reload_exact=True,
                changed_parameter_tensors=len(changed),elapsed_seconds=time.monotonic()-began,
                parameter_count=sum(p.numel() for p in model.parameters()),
                trainable_parameter_count=sum(p.numel() for p in model.parameters() if p.requires_grad),
                admission_weights_not_used_for_training=True,CP_or_external_outcomes_read=False)
    write(run/('GPU_VERIFY_RESULT.json' if gpu else 'CPU_VERIFY_RESULT.json'),report)
    return report

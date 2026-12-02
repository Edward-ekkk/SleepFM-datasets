"""Original window training and paired AHI evaluation, isolated from old jobs."""
from __future__ import annotations

import argparse
import copy
import io
from contextlib import nullcontext
import math
import os
from pathlib import Path
import signal
import time
import traceback

import numpy as np
import torch
from torch.utils.data import DataLoader, RandomSampler
from .vendor_timebase import TimeBaseClassifier
from .runtime import (read, write, sha, now, atomic_torch, validate_sources, check_data,
                      check_run, fitting_rows, set_seed, rng_state, restore_rng)

STOP_REQUESTED = False


def stopping(_signum, _frame):
    global STOP_REQUESTED
    STOP_REQUESTED = True


def original_weights(counts):
    counts = np.asarray(counts, dtype=np.int64)
    if counts.shape != (2,) or np.any(counts <= 0):
        raise ValueError('BOTH_TRAINING_CLASSES_REQUIRED')
    weights = 1 / np.sqrt(counts.astype(np.float64))
    return torch.tensor(weights/weights.mean(), dtype=torch.float32)


def focal(logits, targets, weights, gamma=2.):
    ce = torch.nn.functional.cross_entropy(logits.float(), targets, reduction='none')
    return (weights[targets]*(1-torch.exp(-ce)).pow(gamma)*ce).mean()


def binary_metrics(y, probability, threshold=.5):
    y, p = np.asarray(y), np.asarray(probability)
    if y.ndim != 1 or p.shape != y.shape or not len(y) or not np.isin(y,[0,1]).all() or not np.isfinite(p).all():
        raise ValueError('VALID_BINARY_EVALUATION_REQUIRED')
    cm = np.bincount(2*y.astype(np.int64)+(p>=threshold), minlength=4).reshape(2,2)
    precision = np.divide(np.diag(cm), cm.sum(0), out=np.zeros(2,float),where=cm.sum(0)>0)
    recall = np.divide(np.diag(cm),cm.sum(1),out=np.zeros(2,float),where=cm.sum(1)>0)
    f1 = np.divide(2*precision*recall,precision+recall,out=np.zeros(2,float),where=precision+recall>0)
    return dict(windows=int(len(y)),accuracy=float(np.trace(cm)/len(y)),macro_f1=float(f1.mean()),
                confusion=cm.tolist(),threshold=float(threshold))


def build(config, device):
    model = TimeBaseClassifier(**config['model']).to(device)
    if sum(p.numel() for p in model.parameters()) != 84082:
        raise ValueError('ORIGINAL_FOUR_CHANNEL_H64_REQUIRED')
    return model


def autocast(device):
    return torch.autocast('cuda',dtype=torch.bfloat16) if device.type=='cuda' else nullcontext()


class ResumableOriginalSampler(RandomSampler):
    """Keep original sample order without repeating a worker seed on resume."""
    def __init__(self,dataset,generator,workers,resumed=False):
        super().__init__(dataset,generator=generator)
        self.first=not resumed
        self.workers=workers

    def __iter__(self):
        if self.first or self.workers==0:
            torch.empty((),dtype=torch.int64).random_(generator=self.generator).item()
        self.first=False
        yield from super().__iter__()


def loader(dataset, settings, training=False, generator=None, resumed=False):
    workers = int(settings['workers'])
    sampler=ResumableOriginalSampler(dataset,generator,workers,resumed) if training else None
    worker_generator=torch.Generator().manual_seed(settings.get('seed',42)) if training else generator
    return DataLoader(dataset,batch_size=settings['batch_size'],num_workers=workers,sampler=sampler,
                      generator=worker_generator,pin_memory=True,drop_last=False,
                      persistent_workers=workers>0,**({'prefetch_factor':2} if workers else {}))


@torch.inference_mode()
def predict_dataset(model,dataset,settings,device):
    model.eval()
    ys,ps=[],[]
    for x,y in loader(dataset,settings):
        with autocast(device):
            output=model(x.to(device,non_blocking=True))['main_logits']
        p=output.float().softmax(-1)[:,1]
        if not torch.isfinite(p).all():raise ValueError('NONFINITE_WINDOW_PREDICTION')
        ys.append(y.numpy());ps.append(p.cpu().numpy())
    return np.concatenate(ys),np.concatenate(ps)


def verify(run, gpu=False):
    from .data import WindowDataset
    root,cfg,mc,manifest,admission,identity=check_run(run)
    if gpu:
        before=read(Path(run)/'CPU_RESULT.json')
        if before.get('status')!='PASSED' or before.get('identity')!=identity:
            raise ValueError('BOUND_CPU_RECEIPT_REQUIRED')
        if not os.environ.get('CUDA_VISIBLE_DEVICES') or not torch.cuda.is_available():
            raise ValueError('SCHEDULER_GPU_ALLOCATION_REQUIRED')
    set_seed(cfg['training']['seed'],cfg['training'].get('threads',4))
    device=torch.device('cuda:0' if gpu else 'cpu')
    train_rows=fitting_rows(manifest['rows'],'train',cfg.get('fit_people'))
    ds=WindowDataset(train_rows[:2],mc['task'])
    model=build(cfg,device)
    x,y=next(iter(DataLoader(ds,batch_size=8,num_workers=0)))
    x,y=x.to(device),y.to(device)
    model.train()
    optimizer=torch.optim.AdamW(model.parameters(),lr=cfg['training']['learning_rate'],
                 weight_decay=cfg['training']['weight_decay'],fused=gpu)
    with autocast(device):logits=model(x)['main_logits']
    weights=original_weights(admission['train_class_counts'][mc['task']]).to(device)
    loss=focal(logits,y,weights,cfg['training']['focal_gamma'])
    if not torch.isfinite(loss):raise ValueError('NONFINITE_ADMISSION_LOSS')
    loss.backward(); norm=torch.nn.utils.clip_grad_norm_(model.parameters(),5.,error_if_nonfinite=True)
    optimizer.step()
    model.eval()
    with torch.no_grad(),autocast(device): expected=model(x)['main_logits'].float().cpu()
    restored=build(cfg,device);restored.load_state_dict(model.state_dict());restored.eval()
    with torch.no_grad(),autocast(device): actual=restored(x)['main_logits'].float().cpu()
    torch.testing.assert_close(actual,expected,rtol=0,atol=0)
    checkpoint=io.BytesIO()
    torch.save(dict(model=model.state_dict(),optimizer=optimizer.state_dict(),rng=rng_state()),checkpoint)
    def step(net,opt):
        net.train();opt.zero_grad(set_to_none=True)
        with autocast(device): value=net(x)['main_logits']
        cost=focal(value,y,weights,cfg['training']['focal_gamma'])
        cost.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),5.,error_if_nonfinite=True);opt.step()
        return cost.detach()
    expected_loss=step(model,optimizer)
    checkpoint.seek(0);saved=torch.load(checkpoint,map_location=device,weights_only=False)
    resumed=build(cfg,device)
    resumed.load_state_dict(saved['model'])
    resumed_optimizer=torch.optim.AdamW(resumed.parameters(),lr=cfg['training']['learning_rate'],
                    weight_decay=cfg['training']['weight_decay'],fused=gpu)
    resumed_optimizer.load_state_dict(saved['optimizer'])
    # RNG state tensors must be on CPU even when model tensors load to CUDA.
    saved['rng']['torch']=saved['rng']['torch'].cpu()
    saved['rng']['cuda']=[state.cpu() for state in saved['rng']['cuda']]
    restore_rng(saved['rng'])
    actual_loss=step(resumed,resumed_optimizer)
    torch.testing.assert_close(actual_loss,expected_loss,rtol=0,atol=0)
    for key,value in model.state_dict().items():
        torch.testing.assert_close(resumed.state_dict()[key],value,rtol=0,atol=0)
    result=dict(status='PASSED',time=now(),identity=identity,parameter_count=84082,
                task=mc['task'],loss=float(loss.detach()),gradient_norm=float(norm),
                checkpoint_roundtrip_exact=True,optimizer_rng_resume_next_step_exact=True,probe_weights_discarded=True,
                original_window_architecture=True,GPU_used=gpu,protected_outcomes_read=False)
    write(Path(run)/('GPU_RESULT.json' if gpu else 'CPU_RESULT.json'),result)
    if hasattr(ds,'close'):ds.close()
    return result


def train(run):
    from .data import WindowDataset
    from .inference import select_threshold
    root,cfg,mc,manifest,admission,identity=check_run(run)
    run=Path(run);out=run/'checkpoints';status=run/'logs/STATUS.json'
    receipt=read(run/'GPU_RESULT.json')
    if receipt.get('status')!='PASSED' or receipt.get('identity')!=identity:
        raise ValueError('BOUND_GPU_ADMISSION_REQUIRED')
    if not os.environ.get('CUDA_VISIBLE_DEVICES') or not torch.cuda.is_available():
        raise ValueError('SCHEDULER_GPU_ALLOCATION_REQUIRED')
    settings=cfg['training'];set_seed(settings['seed'],settings.get('threads',4))
    signal.signal(signal.SIGTERM,stopping);signal.signal(signal.SIGINT,stopping)
    device=torch.device('cuda:0');model=build(cfg,device)
    pool={role:fitting_rows(manifest['rows'],role,cfg.get('fit_people')) for role in ('train','val_cal','val_select')}
    train_data=WindowDataset(pool['train'],mc['task'])
    val_data=WindowDataset(pool['val_select'],mc['task'])
    weights=original_weights(train_data.class_counts).to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=settings['learning_rate'],
                 weight_decay=settings['weight_decay'],fused=True)
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer,mode='max',factor=.5,patience=2,min_lr=1e-5)
    generator=torch.Generator().manual_seed(settings['seed'])
    start,best,best_epoch,history=0,-1.,0,[]
    if (out/'last.pt').exists():
        cp=torch.load(out/'last.pt',map_location='cpu',weights_only=False)
        if cp['identity']!=identity:raise ValueError('RESUME_IDENTITY_MISMATCH')
        model.load_state_dict(cp['model']);optimizer.load_state_dict(cp['optimizer']);scheduler.load_state_dict(cp['scheduler'])
        for st in optimizer.state.values():
            for k,v in st.items():
                if torch.is_tensor(v):st[k]=v.to(device)
        start,best,best_epoch,history=cp['epoch'],cp['best'],cp['best_epoch'],cp['history']
        generator.set_state(cp['loader_rng']);restore_rng(cp['rng'])
    elif (out/'best_model.pt').exists():raise ValueError('PARTIAL_RUN_WITHOUT_RESUMABLE_STATE')
    write(out/'TRAINING_POOL.json',dict(task=mc['task'],windows=len(train_data),
          class_counts=np.asarray(train_data.class_counts).tolist(),identity=identity,
          train_people=sorted({r['canonical_person_id'] for r in pool['train']}),
          calibration_people=sorted({r['canonical_person_id'] for r in pool['val_cal']}),
          selection_people=sorted({r['canonical_person_id'] for r in pool['val_select']}),
          reserved_people_used=False,random_initialization=True,old_checkpoint_loaded=False))
    train_loader=loader(train_data,settings,True,generator,resumed=start>0)
    for epoch in range(start,settings['max_epochs']):
        if epoch-best_epoch>=settings['patience'] and best_epoch>0:break
        train_data.validate_sources()
        val_data.validate_sources()
        model.train();seen=0;loss_sum=0.;began=time.monotonic()
        for i,(x,y) in enumerate(train_loader):
            x,y=x.to(device,non_blocking=True),y.to(device,non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with autocast(device):logits=model(x)['main_logits']
            loss=focal(logits,y,weights,settings['focal_gamma'])
            if not torch.isfinite(loss):raise ValueError('NONFINITE_TRAINING_LOSS')
            loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),5.,error_if_nonfinite=True)
            optimizer.step();seen+=len(y);loss_sum+=float(loss.detach())*len(y)
            if i%100==0 or i+1==len(train_loader):
                write(status,dict(time=now(),phase='training',task=mc['task'],epoch=epoch+1,batch=i+1,
                      total_batches=len(train_loader),seen_windows=seen,total_windows=len(train_data),
                      loss=loss_sum/seen,elapsed_seconds=time.monotonic()-began))
        if seen!=len(train_data):raise ValueError('INCOMPLETE_ORIGINAL_WINDOW_POOL')
        write(status,dict(time=now(),phase='window_validation',epoch=epoch+1,task=mc['task']))
        y,p=predict_dataset(model,val_data,settings,device);met=binary_metrics(y,p,.5)
        score=met['macro_f1']
        if score>best+1e-5:
            best,best_epoch=score,epoch+1
            atomic_torch(out/'best_model.pt',dict(identity=identity,model=model.state_dict(),
                         model_config=cfg['model'],epoch=best_epoch,validation_at_05=met))
        scheduler.step(score)
        history.append(dict(time=now(),epoch=epoch+1,train_loss=loss_sum/seen,train_windows=seen,
                            validation_at_05=met,best_epoch=best_epoch,
                            learning_rate=optimizer.param_groups[0]['lr'],seconds=time.monotonic()-began))
        atomic_torch(out/'last.pt',dict(identity=identity,epoch=epoch+1,model=model.state_dict(),
                     optimizer=optimizer.state_dict(),scheduler=scheduler.state_dict(),best=best,best_epoch=best_epoch,
                     history=history,rng=rng_state(),loader_rng=generator.get_state()))
        write(out/'HISTORY.json',history)
        write(status,dict(time=now(),phase='epoch_complete',task=mc['task'],epoch=epoch+1,best_epoch=best_epoch,best_macro_f1=best))
        if STOP_REQUESTED:
            write(status,dict(time=now(),phase='paused_after_complete_epoch',epoch=epoch+1))
            return dict(status='PAUSED_AFTER_COMPLETE_EPOCH')
    cp=torch.load(out/'best_model.pt',map_location=device,weights_only=False);model.load_state_dict(cp['model'])
    cal_data=WindowDataset(pool['val_cal'],mc['task'])
    y,p=predict_dataset(model,cal_data,settings,device)
    threshold_result=select_threshold(y,p) if mc['task']=='respiratory' else None
    if isinstance(threshold_result,tuple):threshold=float(threshold_result[0])
    elif isinstance(threshold_result,dict):threshold=float(threshold_result['threshold'])
    elif threshold_result is None:threshold=.5
    else:threshold=float(threshold_result)
    decoder=dict(threshold=threshold,task=mc['task'],scope='CURRENT VAL_CAL',
                 objective='original window binary Macro-F1' if mc['task']=='respiratory' else 'fixed sleep threshold 0.5',
                 comparison='ge',calibration_metrics=binary_metrics(y,p,threshold),
                 patient_probability_calibration=False,checkpoint_sha256=sha(out/'best_model.pt'))
    write(out/'DECODER.json',decoder)
    result=dict(status='COMPLETE',time=now(),task=mc['task'],identity=identity,
                best_epoch=best_epoch,epochs=len(history),best_window_macro_f1=best,
                best_checkpoint=str(out/'best_model.pt'),checkpoint_sha256=sha(out/'best_model.pt'),
                decoder_sha256=sha(out/'DECODER.json'),scope='CURRENT development window selection, not external test',
                old_checkpoint_loaded=False,probability_calibrated=False)
    write(out/'RESULT.json',result);write(status,dict(time=now(),phase='complete',**{k:v for k,v in result.items() if k!='time'}))
    return result


def evaluate(root):
    # Imported only when both source-bound models have independently completed.
    from .evaluation import evaluate_pair
    return evaluate_pair(Path(root))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',required=True)
    parser.add_argument('--mode',choices=['cpu','gpu','train','evaluate'],required=True)
    args=parser.parse_args()
    try:
        if args.mode in ('cpu','gpu'):result=verify(args.run,args.mode=='gpu')
        elif args.mode=='train':result=train(args.run)
        else:result=evaluate(args.run)
        print(result,flush=True)
        if result.get('status')=='PAUSED_AFTER_COMPLETE_EPOCH':
            raise SystemExit(75)
    except Exception as error:
        write(Path(args.run)/'logs/LAST_ERROR.json',dict(time=now(),mode=args.mode,error=repr(error),traceback=traceback.format_exc()))
        raise


if __name__=='__main__':main()

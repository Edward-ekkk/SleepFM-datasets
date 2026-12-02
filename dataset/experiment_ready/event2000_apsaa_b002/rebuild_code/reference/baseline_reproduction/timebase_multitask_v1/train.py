"""Fresh TimeBase training; separate patient-probability data never enters loss."""
import random
import time
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from event_count_smallcnn.metrics import calculate
from .runtime import read, write, sha, now, guard, install_signals, check_run, atomic_torch
from .data import AllWindows
from .model import build_model
from .infer import predict_population, choose_decoder, point_row, save_predictions, task_metrics

TASK_WEIGHTS = dict(event=1., sleep=1., anchor=.25, onset=.25, offset=.25)


def configure(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(4)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True


def class_weights(counts, device):
    weights = {}
    for key, value in counts.items():
        values = np.asarray(value, float)
        if values.shape != (2,) or (values <= 0).any():
            raise ValueError('TRAIN_BOTH_TASK_CLASSES_REQUIRED:' + key)
        values = 1/np.sqrt(values)
        weights[key] = torch.tensor(values/values.mean(), dtype=torch.float32, device=device)
    return weights


def group_normalizers(batch, weights):
    """Exact weighted-CE denominators for the whole optimizer batch."""
    totals={}
    for name in TASK_WEIGHTS:
        y=batch[name].reshape(-1).long().cpu()
        known=y>=0
        totals[name]=(float(known.sum()) if name=='anchor' else
                      float(weights[name].detach().cpu()[y[known]].sum()))
    return totals


def losses(output, batch, weights, normalizers=None):
    terms = {}
    for name, multiplier in TASK_WEIGHTS.items():
        logits = output.get(name + '_logits')
        if logits is None:
            continue
        logits, labels = logits.reshape(-1, 2).float(), batch[name].reshape(-1).long()
        known = labels >= 0
        if not known.any():
            continue
        logits, labels = logits[known], labels[known]
        if name == 'anchor':
            ce = nn.functional.cross_entropy(logits, labels, reduction='none')
            numerator=(weights[name][labels] * (1-torch.exp(-ce)).square()*ce).sum()
            denominator=normalizers[name] if normalizers is not None else len(labels)
        else:
            numerator=nn.functional.cross_entropy(logits,labels,weight=weights[name],reduction='sum')
            denominator=normalizers[name] if normalizers is not None else weights[name][labels].sum()
        if denominator<=0:
            raise ValueError('INVALID_TASK_NORMALIZER:'+name)
        loss=numerator/denominator
        terms[name] = loss
    if not terms:
        raise ValueError('EMPTY_SUPERVISION_BATCH')
    total = sum(TASK_WEIGHTS[name]*loss for name, loss in terms.items())
    if not torch.isfinite(total):
        raise ValueError('NONFINITE_LOSS')
    return total, terms


def rng_state():
    return dict(python=random.getstate(), numpy=np.random.get_state(), torch=torch.get_rng_state(),
                cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [])


def restore_rng(state):
    random.setstate(state['python'])
    np.random.set_state(state['numpy'])
    torch.set_rng_state(state['torch'])
    if torch.cuda.is_available():
        torch.cuda.set_rng_state_all(state['cuda'])


def train(run, resume=False):
    run = Path(run)
    config, manifest, identity = check_run(run)
    admission = read(run / 'GPU_VERIFY_RESULT.json')
    if admission['status'] != 'PASSED' or admission['identity'] != identity:
        raise ValueError('CURRENT_GPU_ADMISSION_REQUIRED')
    if not torch.cuda.is_available():
        raise ValueError('ONE_REGISTERED_GPU_REQUIRED')
    if (run / 'checkpoints/RESULT.json').exists():
        raise ValueError('COMPLETED_RUN_MUST_REMAIN_FROZEN')
    contract = read(run / 'METHOD_CONTRACT.json')
    settings = contract['training']
    configure(settings['seed'])
    install_signals()
    device = torch.device('cuda:0')
    model = build_model(config['variant'],seed=settings['seed']).to(device)
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),
                                 lr=settings['learning_rate'], weight_decay=settings['weight_decay'])
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', factor=.5, patience=2, min_lr=1e-5)
    dataset = AllWindows(manifest['rows'])
    counts = dataset.class_counts
    weights = class_weights(counts, device)
    people = sorted({row['person_id'] for row in dataset.rows})
    holdout = {row['person_id'] for row in manifest['rows'] if row['analysis_role'].startswith('cp_')}
    if set(people) & holdout:
        raise ValueError('PATIENT_HOLDOUT_IN_BASE_TRAINING')
    cal = [r for r in manifest['rows'] if r['analysis_role']=='val_cal' and r.get('eligible')]
    select = [r for r in manifest['rows'] if r['analysis_role']=='val_select' and r.get('eligible')]
    if not cal or not select:
        raise ValueError('INDEPENDENT_CAL_AND_SELECT_REQUIRED')
    out = run / 'checkpoints'
    write(out / 'IDENTITY.json', identity)
    write(out / 'TRAINING_POOL.json', dict(people=len(people), nights=len(dataset.rows), windows=len(dataset),
          person_ids=people, class_counts=counts, CP_people_overlap=0, old_weights_loaded=False,
          random_initialization=True, all_eligible_windows_per_epoch=True))
    start, best, bad, history, best_folder = 0, -1., 0, [], None
    last = out / 'last.pt'
    if resume:
        checkpoint = torch.load(last, map_location='cpu', weights_only=False)
        if checkpoint['identity'] != identity:
            raise ValueError('RESUME_IDENTITY_MISMATCH')
        model.load_state_dict(checkpoint['model'])
        optimizer.load_state_dict(checkpoint['optimizer'])
        scheduler.load_state_dict(checkpoint['scheduler'])
        start, best, bad, history, best_folder = [checkpoint[k] for k in ['epoch','best','bad','history','best_folder']]
        restore_rng(checkpoint['rng'])
    elif last.exists():
        raise ValueError('EXISTING_RUN_REQUIRES_RESUME')
    status = run / 'logs/STATUS.json'
    accumulation = settings['accumulation_steps']
    for epoch in range(start, settings['max_epochs']):
        if bad >= settings['early_stopping_patience'] and epoch >= settings['minimum_full_epochs']:
            break
        guard()
        dataset.validate_sources()
        generator = torch.Generator().manual_seed(settings['seed']+epoch)
        loader = DataLoader(dataset, batch_size=settings['micro_batch']*accumulation, shuffle=True, generator=generator,
                            num_workers=settings['workers'], pin_memory=True, drop_last=False,
                            persistent_workers=settings['workers']>0,
                            **({'prefetch_factor':2} if settings['workers'] else {}))
        model.train()
        seen, total_loss, began = 0, 0., time.monotonic()
        optimizer.zero_grad(set_to_none=True)
        for i, host_batch in enumerate(loader):
            guard()
            normalizers=group_normalizers(host_batch,weights)
            terms,group_loss={},0.
            for lo in range(0,len(host_batch['x']),settings['micro_batch']):
                guard()
                batch={key:value[lo:lo+settings['micro_batch']].to(device,non_blocking=True)
                       for key,value in host_batch.items()}
                loss,parts=losses(model(batch['x']),batch,weights,normalizers)
                loss.backward()
                group_loss+=float(loss.detach())
                for key,value in parts.items():
                    terms[key]=terms.get(key,0.)+float(value.detach())
            nn.utils.clip_grad_norm_(model.parameters(),5.,error_if_nonfinite=True)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            seen += len(host_batch['x'])
            total_loss += group_loss*len(host_batch['x'])
            if i % 100 == 0 or i+1 == len(loader):
                write(status, dict(time=now(),phase='training',epoch=epoch+1,batch=i+1,total_batches=len(loader),
                      loss=total_loss/seen,seen_windows=seen,total_windows=len(dataset),
                      task_losses=terms, elapsed_seconds=time.monotonic()-began))
        if seen != len(dataset):
            raise ValueError('INCOMPLETE_TRAINING_POOL_COVERAGE')
        del loader
        model.eval()
        cal_predictions = predict_population(model,cal,device,status,'val_cal_inference',epoch+1)
        selected_predictions = predict_population(model,select,device,status,'val_select_inference',epoch+1)
        decoder = choose_decoder(cal,cal_predictions)
        points = [point_row(row,pred,decoder) for row,pred in zip(select,selected_predictions)]
        metrics = calculate(points)
        score = metrics['macro_f1']
        selectable = epoch+1 >= settings['minimum_full_epochs'] and metrics['successful_nights']>0
        improved = selectable and score > best+1e-6
        scheduler.step(score)
        folder = out / 'epochs' / ('epoch%03d_%d' % (epoch+1,time.time_ns()))
        record = dict(time=now(),epoch=epoch+1,train_loss=total_loss/seen,train_windows=seen,
                      full_pool_coverage=True,score=score,selection_metrics=metrics,selectable=selectable,
                      task_metrics=task_metrics(select,selected_predictions,decoder),
                      regression_used=False,CP_read=False,learning_rate=optimizer.param_groups[0]['lr'],
                      epoch_seconds=time.monotonic()-began)
        write(folder / 'METRICS.json',record)
        if improved:
            best,bad,best_folder=score,0,str(folder)
            atomic_torch(folder / 'model.pt',dict(identity=identity,epoch=epoch+1,model=model.state_dict()))
            write(folder / 'DECODER.json',decoder)
            write(folder / 'POINT_CONTRACT.json',dict(**contract['point_prediction'],decoder=decoder,
                  model_id=config['run_id'],checkpoint_sha256=sha(folder / 'model.pt'),
                  clinical_AHI_regression=False,manual_sleep_used=False))
            save_predictions(folder / 'val_select',select,selected_predictions,decoder)
            write(folder / 'SELECT_ROWS.json',points)
        elif selectable:
            bad+=1
        history.append(record)
        atomic_torch(last,dict(identity=identity,epoch=epoch+1,model=model.state_dict(),optimizer=optimizer.state_dict(),
                     scheduler=scheduler.state_dict(),best=best,bad=bad,history=history,best_folder=best_folder,rng=rng_state()))
        write(out / 'HISTORY.json',history)
        write(out / 'BEST.json',dict(path=best_folder,macro_f1=best))
        write(status,dict(time=now(),phase='epoch_complete',epoch=epoch+1,best_macro_f1=best,patience_used=bad))
        del cal_predictions,selected_predictions
    if best_folder is None:
        raise ValueError('NO_QUALIFIED_FINAL_CHECKPOINT')
    folder = Path(best_folder)
    frozen = dict(status='FROZEN',time=now(),identity=identity,CP_people_used_for_fitting=False,external_TEST_read=False)
    for name,key in [('model.pt','checkpoint'),('DECODER.json','decoder'),('POINT_CONTRACT.json','point_contract')]:
        frozen[key+'_path'],frozen[key+'_sha256']=str(folder/name),sha(folder/name)
    write(out / 'FROZEN.json',frozen)
    write(out / 'RESULT.json',dict(status='COMPLETE',time=now(),epochs=len(history),best_folder=best_folder,
          best_macro_f1=best,metrics=calculate(read(folder/'SELECT_ROWS.json'),bootstrap=1000),identity=identity,
          AHI_formula='predicted_event_count * 3600 / predicted_TST_seconds',regression_used=False,CP_read=False,
          scope='VAL_SELECT development, not independent TEST',frozen_sha256=sha(out/'FROZEN.json')))
    write(status,dict(time=now(),phase='complete_training_model_frozen',best_macro_f1=best))

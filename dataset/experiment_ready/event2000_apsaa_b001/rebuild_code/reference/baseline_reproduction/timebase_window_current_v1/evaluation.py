"""Paired original-window AHI readout; patient probabilities are bound later."""
from __future__ import annotations

import os
from pathlib import Path
import traceback

import numpy as np
import torch
from torch.utils.data import DataLoader

from .data import RecordDataset
from .runtime import read, write, sha, now, validate_sources, check_data, check_run, fitting_rows, set_seed
from .train import build, autocast
from .inference import point_prediction, patient_features, evaluate_points
from .inference import FEATURE_REVISION


def load_pair(root,device):
    root=Path(root)
    models,bindings={},{}
    for task in ('respiratory','sleep'):
        run=root/'models'/task
        _,cfg,mc,manifest,admission,identity=check_run(run)
        result=read(run/'checkpoints/RESULT.json')
        checkpoint=run/'checkpoints/best_model.pt'
        decoder=read(run/'checkpoints/DECODER.json')
        if (result.get('status')!='COMPLETE' or result.get('identity')!=identity or
            result.get('checkpoint_sha256')!=sha(checkpoint) or
            result.get('decoder_sha256')!=sha(run/'checkpoints/DECODER.json') or
            decoder.get('checkpoint_sha256')!=sha(checkpoint)):
            raise ValueError('FROZEN_COMPLETE_WINDOW_MODEL_REQUIRED:'+task)
        saved=torch.load(checkpoint,map_location='cpu',weights_only=False)
        if saved['identity']!=identity:raise ValueError('CHECKPOINT_IDENTITY_CHANGED')
        model=build(cfg,device);model.load_state_dict(saved['model']);model.eval()
        models[task]=model
        bindings[task]=dict(checkpoint_sha256=sha(checkpoint),decoder_sha256=sha(run/'checkpoints/DECODER.json'),
                            identity=identity,threshold=decoder['threshold'])
    return models,bindings


@torch.inference_mode()
def infer_record(row,models,settings,device,event_threshold):
    ds=RecordDataset(row,task=None)
    try:
        arrays={'respiratory':[],'sleep':[]}
        for x in DataLoader(ds,batch_size=settings['batch_size'],num_workers=0,pin_memory=True,drop_last=False):
            x=x.to(device,non_blocking=True)
            with autocast(device):
                for task,model in models.items():
                    logits=model(x)['main_logits']
                    probability=logits.float().softmax(-1)[:,1]
                    if not torch.isfinite(probability).all():raise ValueError('NONFINITE_RECORD_PREDICTION')
                    arrays[task].append(probability.cpu().numpy())
        arrays={task:np.concatenate(values) if values else np.zeros(0,np.float32) for task,values in arrays.items()}
        intervals=np.asarray(ds.intervals)
        duration=float(row['recording_seconds'])
        point=point_prediction(intervals,arrays['respiratory'],arrays['sleep'],duration,event_threshold,include_clusters=True)
        features=patient_features(intervals,arrays['respiratory'],arrays['sleep'],duration,event_threshold)
        point.update(record_id=row['record_id'],canonical_person_id=row['canonical_person_id'],
                     features=features,probability_status='NOT_FITTED_PENDING_STRICT_OOF_AND_INDEPENDENT_CALIBRATION',
                     grade_probabilities=None,original_grade_confidence=None,grade_disagreement=None)
        return point,dict(intervals=intervals,respiratory_probability=arrays['respiratory'],sleep_probability=arrays['sleep'])
    finally:
        ds.close()


def evaluate_pair(root):
    root=Path(root).resolve();validate_sources(root)
    manifest,admission=check_data(root);cfg=read(root/'CONFIG.json')
    if not os.environ.get('CUDA_VISIBLE_DEVICES') or not torch.cuda.is_available():
        raise ValueError('SCHEDULER_GPU_ALLOCATION_REQUIRED')
    set_seed(cfg['training']['seed'],cfg['training'].get('threads',4))
    device=torch.device('cuda:0');models,bindings=load_pair(root,device)
    scope=cfg.get('evaluation_scope','CURRENT VAL_SELECT development')
    oof=scope=='strict_oof'
    if oof:
        people=set(cfg['evaluation_people'])
        if not people or not cfg.get('fit_people'):
            raise ValueError('STRICT_OOF_POPULATION_CONTRACT_REQUIRED')
        fitted=set().union(*(set(x) for x in cfg['fit_people'].values()))
        if fitted & people:raise ValueError('OOF_ALL_VISIT_FIT_OVERLAP')
        rows=[r for r in fitting_rows(manifest['rows'],'train')
              if r['canonical_person_id'] in people and r['record_id'].lower().startswith('shhs2')]
        if len(rows)!=len(people) or {r['canonical_person_id'] for r in rows}!=people:
            raise ValueError('EXACT_ONE_SHHS2_OOF_RECORD_PER_PERSON_REQUIRED')
    else:
        rows=fitting_rows(manifest['rows'],'val_select')
    out=root/'evaluation';identity=dict(root_source_release_sha256=sha(root/'SOURCE_RELEASE.json'),
         manifest_sha256=sha(root/'data/MANIFEST.json'),models=bindings,role='strict_oof' if oof else 'val_select')
    if (out/'IDENTITY.json').exists() and read(out/'IDENTITY.json')!=identity:
        raise ValueError('EVALUATION_IDENTITY_CHANGED')
    write(out/'IDENTITY.json',identity)
    points=[];references={r['record_id']:r.get('reference_ahi') for r in rows}
    for i,row in enumerate(rows):
        path=out/'records'/(row['record_id']+'.json')
        if path.exists():
            saved=read(path)
            if saved.get('identity')!=identity:raise ValueError('RECORD_CACHE_IDENTITY_CHANGED')
            point=saved['prediction']
            if point.get('status')=='SUCCESS' and saved.get('arrays_sha256')!=sha(path.with_suffix('.npz')):
                raise ValueError('PREDICTION_ARRAYS_CHANGED')
        else:
            try:
                point,arrays=infer_record(row,models,cfg['training'],device,bindings['respiratory']['threshold'])
                path.parent.mkdir(parents=True,exist_ok=True)
                np.savez_compressed(path.with_suffix('.npz'),**arrays)
            except Exception as error:
                point=dict(record_id=row['record_id'],canonical_person_id=row['canonical_person_id'],
                           status='FAILED',failure_reasons=[repr(error)],traceback=traceback.format_exc(),
                           predicted_ahi=None,original_grade=None,features=None,review_required=True,
                           grade_probabilities=None,original_grade_confidence=None)
            write(path,dict(identity=identity,prediction=point,
                    arrays_sha256=sha(path.with_suffix('.npz')) if point.get('status')=='SUCCESS' else None))
        points.append(point)
        write(out/'STATUS.json',dict(time=now(),phase='development_AHI_inference',completed=i+1,total=len(rows)))
    metrics=evaluate_points(points,references,reference_kind='official_ahi_a0h3a')
    write(out/'PATIENT_RESULTS.json',dict(identity=identity,predictions=points,scope=scope))
    if oof:
        sources={};evidence=[]
        for task in ('respiratory','sleep'):
            run=root/'models'/task
            pool=read(run/'checkpoints/TRAINING_POOL.json')
            if pool.get('identity')!=bindings[task]['identity'] or pool.get('old_checkpoint_loaded') is not False:
                raise ValueError('OOF_TRAINING_POOL_RECEIPT_REQUIRED')
            for key,role in [('train_people','train'),('calibration_people','val_cal'),('selection_people','val_select')]:
                if set(pool[key]) != set(cfg['fit_people'][role]):
                    raise ValueError('OOF_ACTUAL_FITTING_PEOPLE_MISMATCH')
            model_id=sha(run/'checkpoints/RESULT.json')
            sources[model_id]=dict(status='FROZEN',task=task,source_receipts_verified=True,
                checkpoint_sha256=bindings[task]['checkpoint_sha256'],old_checkpoint_loaded=False,
                train_people=pool['train_people'],calibration_people=pool['calibration_people'],
                selection_people=pool['selection_people'],run=str(run),
                result_sha256=sha(run/'checkpoints/RESULT.json'),pool_sha256=sha(run/'checkpoints/TRAINING_POOL.json'))
        for point in points:
            if point.get('status')!='SUCCESS' or point.get('features') is None:
                raise ValueError('OOF_FAILED_PATIENT_REQUIRES_REVIEW:'+point['record_id'])
            evidence.append(dict(canonical_person_id=point['canonical_person_id'],record_id=point['record_id'],
                evidence_type='oof',source_role='train',feature_revision=FEATURE_REVISION,
                features=point['features'],evidence_model_ids=sorted(sources),reference_ahi=references[point['record_id']]))
        from .probability import validate_evidence
        protected={r['canonical_person_id'] for r in manifest['rows'] if r.get('reserved_patient')}
        proof=validate_evidence(evidence,sources,evidence_type='oof',forbidden_people=protected)
        artifacts={str(p.relative_to(out)):sha(p) for p in (out/'records').iterdir() if p.suffix in ('.json','.npz')}
        write(out/'OOF_EVIDENCE.json',dict(identity=identity,rows=evidence,source_models=sources,audit=proof,
                                            prediction_artifacts_sha256=artifacts))
    result=dict(status='COMPLETE',time=now(),identity=identity,metrics=metrics,
                people=len({r['canonical_person_id'] for r in rows}),scope=scope+', not independent test',
                readout='approximate 10s window-cluster AHI',patient_probability_fitted=False,
                exact_event_boundaries=False,CP_outcomes_read=False,external_outcomes_read=False,
                historical_adjusted_reference_metrics=None,
                historical_reference_status='not recomputed; official AHI reported separately, never substituted')
    write(out/'RESULT.json',result)
    write(out/'STATUS.json',dict(time=now(),phase='complete_development_AHI',nights=len(rows)))
    return result

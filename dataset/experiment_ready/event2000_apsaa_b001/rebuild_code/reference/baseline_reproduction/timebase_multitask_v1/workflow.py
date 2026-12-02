"""Final-checkpoint CPU prediction, immutable patient probability handoff."""
from pathlib import Path
import time
import numpy as np
import torch
from .runtime import read,write,sha,now,check_run,check_sources,guard,install_signals
from .model import build_model
from .infer import predict_record,point_row
from .data import Bank


def bind(run):
    run=Path(run)
    check_sources(run)
    config=read(run/'CONFIG.json')
    root=Path(config['shared_data_dir'])
    manifest,admission=root/'MANIFEST.json',root/'PREPARATION_ADMISSION.json'
    if read(admission)['status']!='PASSED':
        raise ValueError('SHARED_DATA_ADMISSION_REQUIRED')
    output=dict(manifest_path=str(manifest),manifest_sha256=sha(manifest),
                admission_path=str(admission),admission_sha256=sha(admission))
    existing=run/'INPUT_BINDING.json'
    if existing.exists() and read(existing)!=output:
        raise ValueError('EXISTING_INPUT_BINDING_CHANGED')
    write(existing,output)
    _,m,identity=check_run(run)
    write(run/'BIND_RESULT.json',dict(status='COMPLETE',time=now(),identity=identity,registered_records=len(m['rows'])))


def predict_patients(run):
    run=Path(run)
    config,_,identity=check_run(run)
    prob=Path(config['probability_run'])
    from patient_confidence.pipeline import check_run as check_probability
    _,split,snapshot=check_probability(prob)
    for path,digest in snapshot['pins'].items():
        if sha(path)!=digest:
            raise ValueError('SOURCE_CHANGED:'+path)
    if torch.cuda.is_available():
        raise ValueError('POST_TRAINING_INFERENCE_MUST_BE_CPU_ONLY')
    torch.set_num_threads(4)
    install_signals()
    saved=torch.load(prob/'snapshot/model.pt',map_location='cpu',weights_only=False)
    if saved['identity']!=identity or saved['epoch']!=snapshot['epoch']:
        raise ValueError('FINAL_CHECKPOINT_IDENTITY_MISMATCH')
    model=build_model(config['variant']).eval()
    model.load_state_dict(saved['model'])
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    decoder=read(prob/'snapshot/DECODER.json')
    rows=read(prob/'CP_PREDICTION_ROWS.json')['rows']
    if len(rows)!=125 or len({r['person_id'] for r in rows})!=125:
        raise ValueError('125_FIXED_PATIENT_PREDICTIONS_REQUIRED')
    if {(r['record_id'],r['person_id']) for r in rows}!={(r['record_id'],r['person_id']) for r in split['rows']}:
        raise ValueError('PATIENT_PREDICTION_POPULATION_CHANGED')
    bank,index,begin=Bank(),[],time.monotonic()
    target=prob/'inference'
    target.mkdir(parents=True,exist_ok=True)
    for i,row in enumerate(rows):
        guard()
        record=row['record_id']
        array_path,point_path=target/(record+'.npz'),target/(record+'.json')
        if array_path.exists() and point_path.exists():
            point=read(point_path)
            if point['snapshot_sha256']!=sha(prob/'SNAPSHOT.json') or point['prediction_sha256']!=sha(array_path):
                raise ValueError('CACHED_PREDICTION_IDENTITY_MISMATCH')
        else:
            # No outcome fields are permitted at this inference boundary.
            if any(key in row for key in ['official_AHI','label','true_AHI']):
                raise ValueError('REFERENCE_OUTCOME_IN_PATIENT_INFERENCE_INPUT')
            pred=predict_record(model,row,torch.device('cpu'),bank)
            if pred.get('status')=='FAILED':
                n=int(row['recording_seconds'])
                pred.update(recording_seconds=float(row['recording_seconds']),
                            event_probability=np.full(n,np.nan,np.float32),sleep_probability=np.full(n,np.nan,np.float32),
                            valid=np.zeros(n,bool),edge_fallback=np.zeros(n,bool))
                if config['variant']=='multitask':
                    pred.update(onset_probability=np.full(n,np.nan,np.float32),offset_probability=np.full(n,np.nan,np.float32))
            point=point_row(row,pred,decoder)
            point.update(recording_seconds=float(row['recording_seconds']))
            for key in ('official_AHI','label'):
                point.pop(key,None)
            tmp=array_path.with_suffix('.pending.npz')
            np.savez_compressed(tmp,**{k:v for k,v in pred.items() if isinstance(v,np.ndarray)})
            tmp.replace(array_path)
            point.update(snapshot_sha256=sha(prob/'SNAPSHOT.json'),prediction_sha256=sha(array_path))
            write(point_path,point)
        index.append(dict(record_id=record,person_id=row['person_id'],analysis_role=row['analysis_role'],
                          prediction_path=str(array_path),prediction_sha256=sha(array_path),
                          point_path=str(point_path),point_sha256=sha(point_path)))
        write(target/'STATUS.json',dict(time=now(),phase='final_TimeBase_CPU_prediction',completed=i+1,total=125,
                                      elapsed_seconds=time.monotonic()-begin,GPU_used=False,outcomes_accessed=False))
    for path,digest in snapshot['pins'].items():
        if sha(path)!=digest:
            raise ValueError('SOURCE_CHANGED_DURING_PATIENT_INFERENCE:'+path)
    check_probability(prob)
    write(target/'RESULT.json',dict(status='COMPLETE',time=now(),rows=index,people=125,
          snapshot_sha256=sha(prob/'SNAPSHOT.json'),GPU_used=False,outcomes_accessed=False,
          baseline_epoch=snapshot['epoch'],baseline_training_completed=True))


def compare(campaign):
    campaign=Path(campaign)
    results={}
    for variant in ('single_task_pair','multitask'):
        base=campaign/'models'/variant
        config,_,_=check_run(base)
        probability=Path(config['probability_run'])
        from patient_confidence.pipeline import check_run as check_probability, check_features, load_outcomes
        protocol,split,_=check_probability(probability)
        point=read(base/'checkpoints/RESULT.json')
        result=read(probability/'RESULT.json')
        if point['status']!='COMPLETE' or result['status']!='COMPLETE':
            raise ValueError('BOTH_VARIANTS_MUST_FINISH_BEFORE_COMPARISON')
        frozen=read(probability/'models/FROZEN.json')
        if sha(probability/'models/FROZEN.json')!=result['frozen_models_sha256'] or sha(probability/'features/RESULT.json')!=frozen['feature_result_sha256']:
            raise ValueError('FINAL_PROBABILITY_OUTPUT_BINDING_CHANGED')
        features=check_features(probability,split)['rows']
        labels,references=load_outcomes(probability,{'evaluation'},split,protocol)
        evaluation=[dict(record_id=r['record_id'],person_id=r['person_id'],eligible=True,
                    label=labels[r['record_id']],official_AHI=references[r['record_id']],
                    predicted_label=r['predicted_label'],predicted_AHI=r['predicted_AHI'])
                    for r in features if r['role']=='evaluation']
        from event_count_smallcnn.metrics import calculate
        point_metrics=calculate(evaluation,bootstrap=1000)
        point_metrics['scope']='Same previously viewed 25 SHHS2 patients; exploratory follow-up'
        results[variant]=dict(base_development=point,patient_probability=result,patient_point_evaluation=point_metrics,
                              GPU_admission=read(base/'GPU_VERIFY_RESULT.json'))
    report=dict(status='COMPLETE',time=now(),results=results,
                scope='Matched TimeBase independent-task versus shared-multitask protocol; separate probability fitting and calibration',
                paired_SHHS2_evaluation='Same previously viewed 25 patients; exploratory, not confirmatory',
                original_single_task_preserved=True,external_test_read=False,
                AHI='predicted independent episode count / predicted sleep hours',
                boundaries='Auxiliary heads trained from individual annotated events; v1 counter remains connected predicted episodes',
                caveats=['Original single-task event labels differ from this clinically aligned 3-percent/arousal target',
                         'Independent-task control has two separate encoders; parameter count is explicitly reported',
                         '900-second trims, required context and signal QC remove observation time; no whole-night imputation',
                         'Endpoint heads are auxiliary and do not themselves split touching predicted event components'])
    write(campaign/'comparison/RESULT.json',report)
    lines=['# TimeBase multitask comparison','','Development and exploratory SHHS2 follow-up are reported separately.','',
           '| Variant | Parameters | VAL_SELECT AHI ACC | VAL_SELECT AHI Macro-F1 | VAL_SELECT AHI MAE |',
           '|---|---:|---:|---:|---:|']
    for variant,data in results.items():
        m=data['base_development']['metrics']
        lines.append(f"| {variant} | {data['GPU_admission']['parameter_count']} | {m['accuracy']:.4f} | {m['macro_f1']:.4f} | {m.get('ahi_mae')} |")
    lines+=['','| Variant | SHHS2 exploratory people | AHI ACC | AHI Macro-F1 | AHI MAE |','|---|---:|---:|---:|---:|']
    for variant,data in results.items():
        m=data['patient_point_evaluation']
        lines.append(f"| {variant} | {m['people']} | {m['accuracy']:.4f} | {m['macro_f1']:.4f} | {m.get('ahi_mae')} |")
    lines+=['','Patient probability scores, reliability curves and review-budget errors are in each variant\'s probability/RESULT.json.','',
            'The 25-patient evaluation was previously viewed. External cohorts remain sealed. No superiority claim is made from development scores alone.']
    (campaign/'comparison/REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


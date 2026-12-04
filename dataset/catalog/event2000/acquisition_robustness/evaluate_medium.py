"""External-only medium-coverage evaluation. Source-native readers, frozen weights and cutoff.

Preflight never invokes the model. Scoring requires a separate per-record training-overlap receipt.
Only confusion counts, checksums and exposure denominators leave the evaluation computer.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys

import numpy as np


THRESHOLD = 0.519871711730957
CHECKPOINT = '7907cf40748054549bbf998f80537aa9ba7a3eb1058c232768feb3381e1ad8da'
DECODER = '156dac37e1b6b9395ff51fc09a33e23f269fd7da74ba3a685c37d0427b13177c'
TRAIN_MANIFEST = '84a0010ee7bf16fcb3ddeb01d429efb641d245db222038991b46c55add80f9c8'
MODEL_CONFIG = '742617e95f9d3bbe0b874a564f8e5d54944ea6e3323f41f4e1d0a7fa4278faa2'
SOURCE_RELEASE = 'd3e625893af7e16b4f807948bab82eaa44efd22ae09c6800ac42597249da6d8f'
EVALUATION_IDENTITY = 'ef4caaf764ed020705a3147fe8e0ea7f4c588878a6621dc413036ca2733eff32'
SENSOR = {'OSASUD':'nasal_pressure', 'PSG_AUDIO':'nasal_pressure', 'isleeps_combined':'thermal',
          'PHYSIONET_2018':'transducer_unspecified'}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as handle:
        result = hashlib.sha256()
        for block in iter(lambda: handle.read(1048576), b''):
            result.update(block)
        return result.hexdigest()


@lru_cache(maxsize=48)
def jsonlines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def open_native(root, row):
    registry = root / row['source_registry']
    reader = registry.parent / 'reader.py'
    check(digest(reader) == row['native_reader_sha256'], 'native_reader_digest')
    check(digest(root/'experiment_ready/common.py') == row['native_common_sha256'], 'native_common_digest')
    check(digest(registry) == row['source_registry_sha256'], 'source_registry_digest')
    check(digest(registry.parent/'admission.json') == row['source_admission_sha256'], 'source_admission_digest')
    sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location('experiment_ready._medium_' + row['native_reader_sha256'][:12], reader)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    kwargs = dict(dataset_id=row['dataset_id'], person_ids=[row['person_group_id']], mode='supervised', dataset_root=root)
    if row['batch'] == '.':
        data = mod.WindowDataset(registry, **kwargs)
    else:
        kwargs.update(domain=row['required_domain'], reference=row['selected_reference'])
        cls = mod.RemainingWindowDataset if row['batch']=='remaining_v1' else mod.Event2000WindowDataset
        data = cls(registry, **kwargs)
    native_rows = data.rows if hasattr(data, 'rows') else data.records
    check(len(native_rows)==1 and native_rows[0]['record_id']==row['record_id'], 'record_binding')
    check(data.class_counts == [row['negative_windows'],row['positive_windows']], 'target_counts')
    starts = np.asarray(data.starts[0]); target = np.asarray(data.targets[0]); total = row['record_duration_seconds']
    check(len(data)==len(starts)==len(target)==row['supervised_windows'], 'supervised_windows')
    check(np.all(starts%10==0) and np.all(np.diff(starts)>0) and starts[0]>=900 and starts[-1]+80<=total-900,'clock')
    check(data.metadata(0)['target_interval_seconds']==[int(starts[0])+40,int(starts[0])+50], 'source_clock')
    with np.load(root / row['source_plan_path'],allow_pickle=False) as plan:
        planned = plan['input_starts_seconds']
        yy = plan[row['selected_array_prefix']+'respiratory_target']
        known = plan[row['selected_array_prefix']+'center_event_all_known']
        check(np.array_equal(known,yy>=0) and np.array_equal(planned[known],starts) and np.array_equal(yy[known],target),'label_binding')
    with np.load(root / row['signal_path'],allow_pickle=False) as signal:
        original_x = signal['x']; valid = signal['signal_valid_1s']
    from experiment_ready.common import strict_starts
    actual, valid = strict_starts(valid, original_x)
    check(np.array_equal(actual,planned) and len(actual)==row['signal_valid_windows'], 'strict_starts_signal_masks')
    for i in [0,len(data)//2,len(data)-1]:
        x, y = data[i]; begin=int(starts[i])*32
        check(x.shape==(4,2560) and x.dtype==np.float32 and np.isfinite(x).all() and y==target[i]
              and np.array_equal(x, original_x[:,begin:begin+2560]), 'native_reader_sample_parity')
    return data, starts, target, actual, valid


def get_positive_retention(root, row, candidates, supervised, signal_starts, target):
    """Reference-positive geometry from pinned original mapped intervals, before quality/known masks."""
    from experiment_ready.common import exact_binary_targets
    path = root / row['reference_intervals_path']
    check(digest(path)==row['reference_intervals_sha256'], 'reference_intervals_digest')
    source = row['dataset_id']; duration=row['record_duration_seconds']; intervals=[]
    raster = np.zeros(duration*32, dtype=np.uint8)
    for event in jsonlines(path):
        if source=='isleeps_combined':
            if (event['dataset_id'], event['record_id']) != (source,row['record_id']):
                continue
            positive = event['apnea_hypopnea_positive'] and event['source_interval_status']=='ready' and not event['uncertain_interval_mask']
        else:
            positive = (event['positive'] and event.get('known',True) and not event.get('source_marked_machine',False)
                        and not event.get('exclude_from_supervision',False))
        if positive:
            left = max(0,event['start_sample32']); right = min(len(raster),event['end_sample32'])
            if right>left:
                raster[left:right] = 1
                intervals.append((left,right))
    nominal = exact_binary_targets(raster,candidates).astype(bool)
    ix = (supervised-900)//10; check(np.array_equal(candidates[ix],supervised), 'centers')
    if not np.array_equal(nominal[ix],target.astype(bool)):
        return {'status':'interval_reconstruction_does_not_reproduce_known_centers', 'available':False}
    counts = dict(mapped_source_positive_intervals=len(intervals), annotated_geometric_positive_centers=int(nominal.sum()),
                  annotated_positive_with_signal_valid_context=int(nominal[(signal_starts-900)//10].sum()),
                  known_positive_centers_scored=int(target.sum()))
    return dict(status='known_targets_exactly_reproduced',available=True,**counts)


def metric(cm):
    tn,fp,fn,tp = map(int,cm)
    def rat(n,d):
        return n/d if d else None
    f1=rat(2*tp,2*tp+fn+fp); f0=rat(2*tn,2*tn+fn+fp)
    return dict(tn=tn,fp=fp,fn=fn,tp=tp,windows=tn+fp+fn+tp,positive_windows=tp+fn,
                sensitivity=rat(tp,tp+fn),precision=rat(tp,tp+fp),specificity=rat(tn,tn+fp),
                positive_f1=f1,macro_f1=(f0+f1)/2 if f0 is not None and f1 is not None else None)


def average_precision(labels, scores):
    total=int(labels.sum())
    if not total:
        return None
    order=np.argsort(-scores,kind='stable'); ranks=np.arange(1,len(order)+1); sorted_scores=scores[order]
    cumulative=np.cumsum(labels[order]); last=np.r_[sorted_scores[1:]!=sorted_scores[:-1],True]
    positives=cumulative[last]
    return float(np.sum(np.diff(np.r_[0,positives])*positives/ranks[last])/total)


def group_report(parts,score_parts):
    rng=np.random.default_rng(27642); result={}
    for key, people in sorted(parts.items()):
        vectors=np.array(list(people.values()),dtype=np.int64); m=metric(vectors.sum(axis=0)); n=len(vectors)
        m['source_person_keys_with_scorable_windows']=n
        scores=score_parts[key]
        m['average_precision']=average_precision(np.concatenate([i[1] for i in scores]),
                                                 np.concatenate([i[2] for i in scores]))
        if n>=2:
            draws=rng.integers(0,n,(5000,n)); samples=vectors[draws].sum(axis=1)
            metrics=[metric(s) for s in samples]
            m['cluster_bootstrap_descriptive_95_percentile']={}
            for k in ['positive_f1','sensitivity','precision','specificity']:
                finite=[a[k] for a in metrics if a[k] is not None]
                m['cluster_bootstrap_descriptive_95_percentile'][k]=dict(interval=np.percentile(finite,[2.5,97.5]).tolist() if finite else None, defined_replicates=len(finite))
            # Exact tied-score AP for the same subject-key resamples; keep one count per unique score.
            people_order={person:i for i,person in enumerate(people)}
            thresholds=np.unique(np.concatenate([i[2] for i in scores]))
            positives=np.zeros((n,len(thresholds)),np.int64); totals=np.zeros_like(positives)
            for person,y,p in scores:
                bins=len(thresholds)-1-np.searchsorted(thresholds,p); who=people_order[person]
                np.add.at(positives[who],bins,y); np.add.at(totals[who],bins,1)
            ap=[]
            for chunk in np.array_split(draws,40):
                weights=np.stack([np.bincount(sample,minlength=n) for sample in chunk])
                pos=weights@positives; cum=np.cumsum(pos,axis=1); at_risk=np.cumsum(weights@totals,axis=1)
                precision=np.divide(cum,at_risk,out=np.zeros(cum.shape),where=at_risk>0)
                has_positive=cum[:,-1]>0
                ap.extend(((precision*pos).sum(axis=1)[has_positive]/cum[has_positive,-1]).tolist())
            m['cluster_bootstrap_descriptive_95_percentile']['average_precision']=dict(interval=np.percentile(ap,[2.5,97.5]).tolist() if ap else None,defined_replicates=len(ap))
        result[key]=m
    return result


def init_frozen(model_root):
    import torch
    cp=model_root/'models/respiratory/checkpoints'; path=cp/'best_model.pt'
    check(digest(path)==CHECKPOINT and digest(cp/'DECODER.json')==DECODER
          and digest(model_root/'data/MANIFEST.json')==TRAIN_MANIFEST and digest(model_root/'CONFIG.json')==MODEL_CONFIG
          and digest(model_root/'SOURCE_RELEASE.json')==SOURCE_RELEASE
          and digest(model_root/'evaluation/IDENTITY.json')==EVALUATION_IDENTITY, 'frozen_model_bindings')
    files=json.loads((model_root/'SOURCE_RELEASE.json').read_bytes())['files']
    check('timebase_window_current_v1/train.py' in files,'registered_runtime_missing')
    for name,expected in files.items():
        if name.startswith('timebase_window_current_v1/') and name.endswith('.py'):
            check(digest(model_root/'code'/name)==expected,'frozen_runtime_changed:'+name)
    check(json.loads((cp/'DECODER.json').read_bytes())['threshold']==THRESHOLD,'decoder_threshold')
    sys.path.insert(0,str(model_root/'code'))
    from timebase_window_current_v1.train import build,autocast
    from timebase_window_current_v1.runtime import set_seed
    set_seed(42,2); device=torch.device('cuda:0')
    network=build(json.loads((model_root/'CONFIG.json').read_bytes()),device)
    network.load_state_dict(torch.load(path,map_location='cpu',weights_only=False)['model'],strict=True)
    network.eval(); check(sum(p.numel() for p in network.parameters())==84082, 'model_parameters')
    def predict(x):
        with torch.inference_mode(), autocast(device):
            logits=network(torch.from_numpy(np.ascontiguousarray(x)).to(device))['main_logits'].float()
            return logits.softmax(-1)[:,1].cpu().numpy()
    return predict


def device_fail_masks(root,row,starts):
    if row['dataset_id']!='PSG_AUDIO':
        return {},None
    path = (root/row['source_registry']).parent/'native_source_validation.jsonl'
    [audit]=[r for r in jsonlines(path) if r['record_id']==row['record_id']]
    intervals=[i for i in audit['device_channel_failure_intervals'] if i['original_channel_label'] in {'CanFlow','SpO2','THO','ABD'}]
    counts=Counter(i['original_channel_label'] for i in intervals)
    near=np.zeros(len(starts),bool); inside=np.zeros(len(starts),bool); inside_center=np.zeros(len(starts),bool)
    for i in intervals:
        lo=float(i['onset']); hi=min(row['record_duration_seconds'],float(i.get('known_intersection_end',i['end'])))
        near |= (starts-80<hi)&(starts+160>lo)
        inside |= (starts<hi)&(starts+80>lo)
        inside_center |= (starts+40<hi)&(starts+50>lo)
    if row['selected_reference']=='original_RML_manual_events_all_ChannelFail_unknown_v2':
        check(not inside_center.any(),'device_failure_unknown_reference')
    return {'PSGAudio_fail_overlaps_context':inside,'PSGAudio_nearby_fail_only':near&~inside,
            'PSGAudio_no_fail_within_80s_of_context':~near},dict(native_failure_intervals_by_required_RML_channel=dict(counts),
            context_overlaps_logged_failure=int(inside.sum()),target_overlaps_logged_failure=int(inside_center.sum()),
            scored_contexts_within_80s_of_failure_but_not_overlapping=int((near&~inside).sum()))


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--model-root',type=Path,help='Frozen model run version directory (required for prediction)')
    parser.add_argument('--source-root',type=Path,required=True); parser.add_argument('--local-source-root',type=Path,required=True)
    parser.add_argument('--dedup',type=Path); parser.add_argument('--preflight',action='store_true'); parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(); manifest=json.loads(args.manifest.read_bytes()); rows=manifest['records']
    check(len(rows)==len({r['record_key'] for r in rows})==17, 'bound_roster')
    keys={r['record_key'] for r in rows}; parts=defaultdict(dict); score_parts=defaultdict(list); results=[]; predict=None
    gates={}
    if not args.preflight:
        check(args.dedup is not None and args.model_root is not None,'training_dedup_and_model_root_required')
        receipt=json.loads(args.dedup.read_bytes()); gate_rows=receipt['records']
        check(receipt['status']=='COMPLETE' and receipt['error_references']==0 and receipt['inputs']['manifest_sha256']==TRAIN_MANIFEST,
              'dedup_completed_against_frozen_training_manifest')
        check(receipt['scope']['fitted_nights']==6173 and receipt['scope']['fitted_people']==4316,
              'dedup_fitted_training_scope')
        check(len(gate_rows)==len(keys) and {g['record_key'] for g in gate_rows}==keys,'complete_gate_binding')
        gates={g['record_key']:g for g in gate_rows}
        for candidate in rows:
            g=gates[candidate['record_key']]
            check(g['source_signal_sha256']==candidate['source_signal_sha256'] and g['person_group_id']==candidate['person_group_id']
                  and g['fitted_nights_screened']==6173 and isinstance(g['release_for_frozen_inference'],bool),
                  'gate_waveform_identity_or_training_coverage_mismatch:'+candidate['record_key'])
    for r in rows:
        key=r['record_key']; result={'record_key':key,'dataset_id':r['dataset_id'],'source_person_key':r['person_group_id']}
        if not args.preflight and gates[key]['release_for_frozen_inference'] is not True:
            result['status']='dedup_not_released'; results.append(result); continue
        root=(args.local_source_root if r['dataset_id'] in {'isleeps_combined','OSASUD'} else args.source_root).resolve()
        data, starts, y, all_valid, valid=open_native(root,r)
        possible=np.arange(900,r['record_duration_seconds']-900-79,10,dtype=np.int64)
        check(len(possible)==r['geometric_windows'], 'geometric_windows')
        retention=get_positive_retention(root,r,possible,starts,all_valid,y)
        drop_prefix=np.r_[0,np.cumsum(~valid,dtype=np.int64)]
        near=(drop_prefix[np.minimum(starts+160,len(valid))]-drop_prefix[np.maximum(starts-80,0)])>0
        masks,fail=device_fail_masks(root,r,starts)
        result.update(geometric_windows=len(possible),signal_valid_windows=len(all_valid),supervised_windows=len(y),
                      positive_windows=int(y.sum()),signal_coverage=len(all_valid)/len(possible),known_fraction=len(y)/len(all_valid),
                      invalid_context_windows=len(possible)-len(all_valid),unknown_signal_valid_windows=len(all_valid)-len(y),
                      sensor=SENSOR[r['dataset_id']],native_reference=r['selected_reference'],positive_annotation_retention=retention,device_logged_failure=fail,
                      supervised_valid_near_masked_seconds=int(near.sum()))
        if not args.preflight:
            if predict is None:
                predict=init_frozen(args.model_root)
            probabilities=[]
            for begin in range(0,len(data),64):
                samples=[data[i] for i in range(begin,min(begin+64,len(data)))]
                x=np.stack([a[0] for a in samples]); received=np.array([a[1] for a in samples]); end=begin+len(samples)
                check(x.dtype==np.float32 and np.isfinite(x).all() and np.array_equal(received,y[begin:end]), 'batch_input_parity')
                probabilities.append(predict(x))
            prob=np.concatenate(probabilities); check(prob.shape==y.shape and np.isfinite(prob).all(),'prediction_coverage')
            pred=(prob>=THRESHOLD).astype(int); encoded=2*y+pred; all_windows=np.ones(len(y),bool)
            masks.update({'all_evaluable':all_windows,'source/'+r['dataset_id']:all_windows,'sensor/'+SENSOR[r['dataset_id']]:all_windows,
                          'retained_context_within_80s_of_masked_second':near,'retained_context_farther_from_masked_seconds':~near,
                          'source_quality/'+r['dataset_id']+'/within_80s_of_masked_second':near,
                          'source_quality/'+r['dataset_id']+'/farther_from_masked_seconds':~near,
                          'coverage/'+('[0.70,0.75)' if r['signal_window_coverage']<.75 else '[0.75,0.80)'):all_windows})
            for stratum,mask in masks.items():
                if mask.any():
                    person=r['person_group_id']; current=parts[stratum].get(person,np.zeros(4,dtype=np.int64))
                    parts[stratum][person]=current+np.bincount(encoded[mask],minlength=4)
                    score_parts[stratum].append((person,y[mask],prob[mask]))
            window_metrics=metric(np.bincount(encoded,minlength=4)); window_metrics['average_precision']=average_precision(y,prob)
            result.update(status='scored',window_metrics=window_metrics,prediction_probability_float32_sha256=hashlib.sha256(prob.astype('<f4').tobytes()).hexdigest())
        else:
            result['status']='signal_plan_source_reader_verified'
        results.append(result); data.close(); print(key,result['status'],len(y),flush=True)
    output=dict(status='preflight_no_model_invoked' if args.preflight else 'finished',manifest_sha256=digest(args.manifest),
                dedup_receipt_sha256=digest(args.dedup) if args.dedup else None,
                frozen_checkpoint_sha256=CHECKPOINT,frozen_decoder_sha256=DECODER,threshold=THRESHOLD,seed=42,
                model_release_sha256=SOURCE_RELEASE,model_config_sha256=MODEL_CONFIG,evaluation_identity_sha256=EVALUATION_IDENTITY,
                evaluation_code_sha256=digest(Path(__file__)),
                model='TimeBase H64, 84082 parameters, GPU bf16 autocast, [Flow,SpO2,Thor,Abdo], 32 Hz, 80 s context, 10 s center',
                records=results,groups=group_report(parts,score_parts),attempted_roster=17,
                model_scored_records=sum(r['status']=='scored' for r in results),
                outcome='Native binary respiratory-event-window classification on signal-valid contexts with known reference centers; no clinical AHI or whole-event sensitivity.',
                retention_denominator='All centers meeting the native marked-positive interval overlap rule on the trimmed geometric grid, before signal quality and reference-known masks; may include centers where the reference is unknown. This denominator cannot identify unannotated physiological events, including during signal failures.',
                quality='Within 80 s of a masked second means strictly outside the valid 80 s context, distance <80 s on either side. Mask causes differ by source. PSG-Audio RML CanFlow/SpO2/THO/ABD failures analyzed separately; a logged failure can be in context outside known target center.',
                CI='5000 seeded subject-key cluster bootstrap draws with replacement; window-micro metrics; independent people across anonymous sources unproven; intervals with 2 or 5 keys descriptive only. Sensor strata confounded by cohort and scoring rules.')
    args.out.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()

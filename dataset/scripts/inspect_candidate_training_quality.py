"""Read-only v2 quality screening for PROVISIONAL candidates; never grants admission.

Checks the actual plan and receipt before expensive cross-cohort dedup/publication.
Does not modify the candidate, fabricate FINAL state, or change the training index.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json
import numpy as np

ROOT=Path(__file__).resolve().parents[1]

def read(path):return json.loads(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(condition,message):
    if not condition:raise ValueError(message)

def inspect(receipt_path,plan_path):
    folder=ROOT/'experiment_ready/training_ready_v2'
    index=read(ROOT/'experiment_ready/EXPERIMENT_INDEX.json');admission=read(folder/'admission.json')
    require(index['schema']=='active_training_index_v2','ACTIVE_V2_REQUIRED')
    require(sha(folder/'admission.json')==index['active_training_admission_sha256'],'ADMISSION_HASH_MISMATCH')
    for name in ['POLICY.json','audit.py']:
        require(sha(folder/name)==admission['files_sha256'][name],'FROZEN_POLICY_OR_AUDIT_CHANGED')
    policy=read(folder/'POLICY.json')
    require(policy['policy_id']=='training_ready_v2_4h_80_80','UNSUPPORTED_POLICY')
    spec=importlib.util.spec_from_file_location('_frozen_training_audit',folder/'audit.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    receipt=read(receipt_path);row=receipt['record'];reference=audit.select_reference(row)
    geometry=dict(channels=['Flow','SpO2','Thor','Abdo'],sampling_hz=32,input_seconds=80,
                  target_seconds=[40,50],stride_seconds=10,trim_each_end_seconds=900,dtype='float32')
    require(row['input_geometry']==geometry,'SOURCE_GEOMETRY_CHANGED')
    require(sha(plan_path)==row['plan_sha256'],'PLAN_HASH_MISMATCH')
    duration=audit.record_duration(row);prefix=reference['array_prefix']
    with np.load(plan_path,allow_pickle=False) as data:
        starts=data['input_starts_seconds'].copy();targets=data[prefix+'respiratory_target'].copy()
        known=data[prefix+'center_event_all_known'].copy()
    require(starts.ndim==1 and starts.dtype.kind in 'iu','INVALID_STARTS')
    require(np.all(np.diff(starts)>0) and np.all((starts-900)%10==0),'DUPLICATE_OR_OFF_GRID_WINDOWS')
    require(np.all(starts>=900) and np.all(starts+80<=duration-900),'WINDOW_OUTSIDE_TRIMMED_RECORD')
    require(targets.shape==starts.shape and np.isin(targets,[-1,0,1]).all(),'INVALID_TARGETS')
    require(known.shape==starts.shape and known.dtype.kind=='b' and np.array_equal(known,targets>=0),'KNOWN_MASK_TARGET_DISAGREEMENT')
    n=len(starts);supervised=int(known.sum());classes=[int((targets==i).sum()) for i in (0,1)]
    require(n==row.get('strict_inference_windows',row.get('inference_windows')),'INPUT_COUNT_MISMATCH')
    require(supervised==reference['supervised_windows'] and classes==reference['class_counts'],'SUPERVISION_COUNT_MISMATCH')
    possible=max(0,(duration-1880)//10+1);require(n<=possible,'IMPOSSIBLE_WINDOW_COUNT')
    signal_union,signal_longest=audit.union_stats(starts,80)
    target_union,target_longest=audit.union_stats(starts[known]+40,10)
    require(target_union==supervised*10,'TARGET_OVERLAP')
    reasons=[]
    if target_union<policy['minimum_unique_supervised_target_seconds']:reasons.append('SUPERVISION_LT_4H')
    if supervised<policy['minimum_supervised_windows']:reasons.append('SUPERVISED_WINDOWS_LT_1440')
    if possible==0 or n*5<possible*4:reasons.append('SIGNAL_WINDOW_COVERAGE_LT_80PCT')
    if n==0 or supervised*5<n*4:reasons.append('KNOWN_LABEL_FRACTION_LT_80PCT')
    if row['dataset_id'] in policy['excluded_from_adult_goal_datasets']:reasons.append('SEPARATE_NEONATAL_DOMAIN_NOT_ADULT_GOAL')
    return dict(status='EXCLUDED_FROM_TRAINING_V2' if reasons else 'QUANTITATIVE_PASS_PENDING_ALL_ADMISSION_GATES',
        dataset_id=row['dataset_id'],record_id=row['record_id'],policy_id=policy['policy_id'],policy_sha256=sha(folder/'POLICY.json'),
        source_receipt_sha256=sha(receipt_path),source_plan_sha256=sha(plan_path),inspector_sha256=sha(__file__),
        selected_reference=reference['reference'],selected_array_prefix=prefix,required_domain=row.get('required_domain'),
        record_duration_seconds=duration,geometric_windows=possible,signal_valid_windows=n,
        supervised_windows=supervised,positive_windows=classes[1],negative_windows=classes[0],unknown_target_windows=n-supervised,
        unique_supervised_target_seconds=target_union,longest_supervised_target_run_seconds=target_longest,
        usable_signal_context_union_seconds=signal_union,longest_signal_context_seconds=signal_longest,
        signal_window_coverage=n/possible if possible else 0,known_label_fraction=supervised/n if n else 0,
        even_geometric_max_below_1440=possible<1440,rejection_reasons=reasons,new_goal_count=0,
        source_registry_state_unchanged=row.get('registry_state'),experiment_ready_modified=False,
        waveform_quality_recomputed=False,full_cross_cohort_dedup_performed=False,
        scope='Actual plan hash, geometry, every input start, target, known mask, count and exact union checked. Native waveform QC is inherited from candidate generation and not re-established by this screening. A quantitative pass still requires all access, clock, annotation, domain, waveform/dedup, CURRENT, reader and publication gates.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt',type=Path,required=True);parser.add_argument('--plan',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    result=inspect(args.receipt,args.plan)
    protected=[args.receipt.resolve(),args.plan.resolve()]
    require(args.output.resolve() not in protected,'OUTPUT_WOULD_OVERWRITE_INPUT')
    require(not args.output.resolve().is_relative_to((ROOT/'experiment_ready').resolve()),'SCREENING_CANNOT_WRITE_EXPERIMENT_READY')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:result[k] for k in ['status','record_id','signal_valid_windows','supervised_windows','unique_supervised_target_seconds','rejection_reasons']}))

if __name__=='__main__':main()

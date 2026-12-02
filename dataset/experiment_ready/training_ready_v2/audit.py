"""Deterministic plan-level training-quality audit; no waveform or plan is exported.

Durations describe unions of eligible windows, not sleep time or independent people.
Uses immutable prior source QC/clock/annotation decisions and verifies plan SHA256.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,math
import numpy as np

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def require(value,message):
    if not value:raise ValueError(message)

def union_stats(starts,width):
    """Exact union length and longest connected component of half-open intervals."""
    starts=np.asarray(starts,dtype=np.int64)
    if not len(starts):return 0,0
    left=int(starts[0]);right=left+width;total=longest=0
    for value in starts[1:]:
        value=int(value)
        if value>right:
            total+=right-left;longest=max(longest,right-left);left=value
        right=max(right,value+width)
    total+=right-left;longest=max(longest,right-left)
    return total,longest

def disjoint_context_count(starts,width=80):
    count=0;right=-1
    for start in starts:
        if int(start)>=right:count+=1;right=int(start)+width
    return count

def record_duration(row):
    values=[row[k] for k in ('signal_duration_seconds','duration_seconds') if k in row]
    if not values:
        shape=row.get('normalized_shape') or row.get('signal_shape')
        if shape:values=[shape[1]/32]
    if not values:values=[row[k] for k in ('source_recording_seconds','source_duration_seconds') if k in row]
    require(bool(values),'RECORD_DURATION_MISSING')
    value=float(values[0]);require(math.isfinite(value) and value>0,'INVALID_RECORD_DURATION')
    return math.floor(value)

def select_reference(row):
    refs=row.get('references')
    if not refs:return {'reference':'native_manual','array_prefix':'','supervised_windows':row['supervised_windows'],'class_counts':row['class_counts']}
    valid=[r for r in refs if r.get('can_supervise_after_admission') is True]
    require(bool(valid),'NO_ADMITTED_MANUAL_REFERENCE')
    # Frozen registry order, never maximize retained records after seeing quality.
    return valid[0]

def metrics(entry,plan,policy):
    row=entry['record'];key=row['dataset_id']+':'+row.get('canonical_record_id',row['record_id'])
    require(policy['policy_id']=='training_ready_v2_4h_80_80' and policy['minimum_unique_supervised_target_seconds']==14400
            and policy['minimum_supervised_windows']==1440 and policy['minimum_signal_window_coverage']==0.8
            and policy['minimum_known_label_fraction_of_signal_windows']==0.8,'FROZEN_V2_POLICY_CHANGED')
    geometry=row['input_geometry']
    require(geometry['channels']==['Flow','SpO2','Thor','Abdo'] and geometry['sampling_hz']==32
            and geometry['input_seconds']==80 and geometry['target_seconds']==[40,50]
            and geometry['stride_seconds']==10 and geometry['trim_each_end_seconds']==900
            and geometry['dtype']=='float32','SOURCE_GEOMETRY_CHANGED')
    require(sha(plan)==row['plan_sha256'],'PLAN_HASH_MISMATCH:'+key)
    require(row['registry_state']=='FINAL' and row['event_training_ready'] is True,'LEGACY_ADMISSION_NOT_FINAL')
    reference=select_reference(row);prefix=reference['array_prefix']
    with np.load(plan,allow_pickle=False) as data:
        starts=data['input_starts_seconds'].copy();targets=data[prefix+'respiratory_target'].copy()
        known=data[prefix+'center_event_all_known'].copy()
    duration=record_duration(row)
    require(starts.ndim==1 and starts.dtype.kind in 'iu' and len(starts)>0,'INVALID_INPUT_STARTS')
    require(np.all(np.diff(starts)>0) and np.all((starts-900)%10==0),'DUPLICATE_OR_OFF_GRID_WINDOWS')
    require(np.all(starts>=900) and np.all(starts+80<=duration-900),'WINDOW_OUTSIDE_TRIMMED_RECORD')
    require(targets.shape==starts.shape and np.isin(targets,[-1,0,1]).all(),'INVALID_TARGETS')
    require(known.shape==starts.shape and known.dtype.kind=='b' and np.array_equal(known,targets>=0),'KNOWN_MASK_TARGET_DISAGREEMENT')
    n_input=len(starts);selected=starts[known];n_supervised=len(selected)
    classes=[int((targets==i).sum()) for i in (0,1)]
    expected_n=row.get('strict_inference_windows',row.get('inference_windows'))
    require(n_input==expected_n,'INFERENCE_COUNT_MISMATCH:'+key)
    require(n_supervised==reference['supervised_windows'] and classes==reference['class_counts'],'SUPERVISION_COUNT_MISMATCH:'+key)
    possible=max(0,(duration-1800-80)//10+1)
    require(0<n_input<=possible,'IMPOSSIBLE_WINDOW_COUNT')
    signal_union,signal_longest=union_stats(starts,80)
    supervision_union,longest_supervision=union_stats(selected+40,10)
    supervised_context_union,_=union_stats(selected,80)
    require(supervision_union==n_supervised*10,'TARGET_OVERLAP_WOULD_INFLATE_TIME')
    domain=row.get('required_domain') or {'UCDDB':'adult_thermal_legacy_native_manual','isleeps_combined':'adult_stroke_thermal_native_manual','PSG_IPA':'adult_PSG_IPA_nasal_pressure_native_manual'}.get(row['dataset_id'])
    require(bool(domain),'EXPLICIT_DOMAIN_REQUIRED')
    reasons=[]
    if supervision_union<policy['minimum_unique_supervised_target_seconds']:reasons.append('SUPERVISION_LT_4H')
    if n_supervised<policy['minimum_supervised_windows']:reasons.append('SUPERVISED_WINDOWS_LT_1440')
    if n_input*5<possible*4:reasons.append('SIGNAL_WINDOW_COVERAGE_LT_80PCT')
    if n_supervised*5<n_input*4:reasons.append('KNOWN_LABEL_FRACTION_LT_80PCT')
    quantitative_pass=not reasons
    if row['dataset_id'] in policy['excluded_from_adult_goal_datasets']:reasons.append('SEPARATE_NEONATAL_DOMAIN_NOT_ADULT_GOAL')
    pool=('adult_thermal_domain' if 'thermal' in domain or row['dataset_id']=='UCDDB' else
          'MGH_mixed_treatment_unspecified_airflow_domain' if row['dataset_id']=='PHYSIONET_2018' else
          'neonatal_separate_domain' if row['dataset_id']=='neonatal_robin' else 'adult_nasal_pressure_domain')
    return {'record_key':key,'dataset_id':row['dataset_id'],'record_id':row['record_id'],
        'person_group_id':row['person_group_id'],'batch':entry['batch'],'source_registry':entry['source_registry'],
        'source_registry_sha256':entry['source_registry_sha256'],'source_admission_sha256':entry['source_admission_sha256'],
        'source_plan_path':row['plan_path'],'source_plan_sha256':row['plan_sha256'],
        'source_signal_sha256':row.get('signal_sha256',row.get('signal_npz_sha256')),
        'selected_reference':reference['reference'],'selected_array_prefix':prefix,
        'required_domain':domain,'experiment_pool':pool,'record_duration_seconds':duration,
        'retained_span_seconds':duration-1800,'geometric_windows':possible,'signal_valid_windows':n_input,
        'signal_window_coverage':n_input/possible,'usable_signal_context_union_seconds':signal_union,
        'longest_signal_context_seconds':signal_longest,'supervised_windows':n_supervised,
        'positive_windows':classes[1],'negative_windows':classes[0],'unknown_target_windows':n_input-n_supervised,
        'unique_supervised_target_seconds':supervision_union,'known_label_fraction':n_supervised/n_input,
        'supervision_fraction_of_geometric_windows':n_supervised/possible,
        'supervised_context_union_seconds':supervised_context_union,
        'longest_supervised_target_run_seconds':longest_supervision,
        'disjoint_80s_supervised_context_windows':disjoint_context_count(selected),
        'quantitative_quality_pass':quantitative_pass,'training_ready_v2':not reasons,
        'rejection_reasons':reasons,'policy_id':policy['policy_id'],
        'independent_people_proven':False,'clinical_AHI3A_equivalence':False,
        'automatic_cross_domain_pooling':False,'split_assignment':None}

def find_plan(entry,roots):
    row=entry['record'];rel=PurePosixPath(row['plan_path'])
    require(not rel.is_absolute() and '..' not in rel.parts and rel.suffix=='.npz','UNSAFE_PLAN_PATH')
    for root in roots:
        root=Path(root).resolve();p=(root/str(rel)).resolve()
        require(p.is_relative_to(root),'PLAN_OUTSIDE_ROOT')
        if p.is_file() and sha(p)==row['plan_sha256']:return p
    raise ValueError('VERIFIED_PLAN_NOT_FOUND:'+row['dataset_id']+':'+row['record_id'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--entries',type=Path,required=True);p.add_argument('--policy',type=Path,required=True)
    p.add_argument('--plan-roots',type=Path,nargs='+',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();policy=json.loads(a.policy.read_bytes());entries=json.loads(a.entries.read_bytes())
    out=[metrics(entry,find_plan(entry,a.plan_roots),policy) for entry in entries]
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(''.join(json.dumps(row,separators=(',',':'))+'\n' for row in out),encoding='utf-8',newline='\n')
    print(json.dumps({'status':'PASS','records':len(out),'supervised_windows':sum(r['supervised_windows'] for r in out),'output_sha256':sha(a.output)}))

if __name__=='__main__':main()

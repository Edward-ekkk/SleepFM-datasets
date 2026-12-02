"""Verify the additional cohort admission and downloaded LFS payloads."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import rows,sha,require,relative_path,strict_starts
from experiment_ready.additional_v1.reader import AdditionalWindowDataset,PROTOCOL


def verify():
    folder=Path(__file__).resolve().parent;root=folder.parents[1]
    admission=json.loads((folder/'admission.json').read_text(encoding='utf-8'))
    require(admission['status']=='FINAL' and admission['protocol']==PROTOCOL,'FINAL_ADMISSION_REQUIRED')
    checked={}
    def check(path,digest):
        if path not in checked:checked[path]=sha(relative_path(root,path))
        require(checked[path]==digest,'HASH_MISMATCH:'+path)
    for p,h in admission['registry_hashes'].items():check(p,h)
    for e in admission['admission_evidence']:check(e['path'],e['sha256'])
    math=json.loads((folder/'evidence/actual_current_math_validation.json').read_text(encoding='utf-8'))
    cpu=json.loads((folder/'evidence/actual_current_cpu_validation.json').read_text(encoding='utf-8'))
    require(math['status']=='PASS' and cpu['status']=='PASS' and cpu['admission_sha256']==sha(folder/'admission.json'),'CURRENT_MATH_AND_CPU_VALIDATION_REQUIRED')
    for proof in [math,cpu]:
        for p,h in proof['adapter_source_sha256'].items():require(sha(folder/p)==h,'VALIDATED_CODE_CHANGED:'+p)
    binding=json.loads((folder/'evidence/published_dedup_algorithm_binding.json').read_text(encoding='utf-8'))
    require(binding['status']=='PASS' and sha(folder/'dedup_algorithm.py')==binding['published_algorithm_sha256'],'PUBLISHED_DUPLICATE_ARITHMETIC_CHANGED')
    check(admission['payload_manifest_path'],admission['payload_manifest_sha256'])
    payloads=rows(folder/'payloads.jsonl')
    require(len({p['path'] for p in payloads})==len(payloads),'DUPLICATE_PAYLOAD_PATH')
    for p in payloads:
        check(p['path'],p['sha256']);require(relative_path(root,p['path']).stat().st_size==p['bytes'],'PAYLOAD_SIZE_CHANGED')
    allrows=rows(folder/'all_records.jsonl');events=rows(folder/'registry.jsonl');inference=rows(folder/'inference_registry.jsonl')
    require(len(allrows)==102 and len({(r['dataset_id'],r['record_id']) for r in allrows})==102,'ALL102_UNIQUE_SOURCE_RECORDS_REQUIRED')
    require(events==[r for r in allrows if r['event_training_ready']],'EVENT_SUBSET_CHANGED')
    require(inference==[r for r in allrows if r['inference_ready']],'INFERENCE_SUBSET_CHANGED')
    require({(r['dataset_id'],r['record_id']) for r in cpu['records']}=={(r['dataset_id'],r['record_id']) for r in inference},'CPU_ADMITTED_RECORD_COVERAGE_CHANGED')
    require(rows(folder/'held_from_supervision.jsonl')==[r for r in allrows if not r['event_training_ready']],'HOLD_COMPLEMENT_CHANGED')
    windows=0;views=0;view_windows=0
    for r in allrows:
        require(r['registry_state']=='FINAL' and all(type(r[k]) is bool for k in ['inference_ready','event_training_ready','manual_sleep_reference_ready']),'TYPED_FINAL_RECORD_REQUIRED')
        if not r['inference_ready']:continue
        d=r['duplicate_review'];require(d['signal_screen_complete'] is True and d['unresolved_candidate'] is False and d['verified_existing_overlap'] is False and d['admission']=='PASS','DUPLICATE_REVIEW_HOLD')
        check(r['signal_path'],r['signal_sha256']);check(r['plan_path'],r['plan_sha256'])
        with np.load(relative_path(root,r['signal_path']),allow_pickle=False) as s:
            expected,_=strict_starts(s['signal_valid_1s'],s['x'])
        with np.load(relative_path(root,r['plan_path']),allow_pickle=False) as p:
            require(np.array_equal(expected,p['input_starts_seconds']) and len(expected)==r['strict_inference_windows'],'SIGNAL_PLAN_CHANGED')
            windows+=len(expected)
            for ref in r['references']:
                prefix=ref['array_prefix'];y=p[prefix+'respiratory_target'];known=p[prefix+'center_event_all_known'];sleep=p[prefix+'center_manual_sleep_1s']
                require(y.shape==(len(expected),) and np.isin(y,[-1,0,1]).all() and np.array_equal(y>=0,known),'TARGET_MASK_CHANGED')
                require(int(known.sum())==ref['supervised_windows'] and [int((y==c).sum()) for c in [0,1]]==ref['class_counts'],'TARGET_COUNTS_CHANGED')
                require(sleep.shape==(len(expected),10) and np.isin(sleep,[-1,0,1]).all() and np.array_equal(sleep>=0,p[prefix+'center_manual_sleep_known']),'SLEEP_MASK_CHANGED')
                if r['event_training_ready'] and ref['can_supervise_after_admission']:views+=1;view_windows+=int(known.sum())
    require(windows==admission['counts']['signal_only_windows'],'INFERENCE_WINDOW_TOTAL_CHANGED')
    for ds in sorted({r['dataset_id'] for r in inference}):
        selected=[r['person_group_id'] for r in inference if r['dataset_id']==ds]
        data=AdditionalWindowDataset(folder/'inference_registry.jsonl',dataset_id=ds,person_ids=selected,mode='inference',allow_pressure_flow=True)
        data.close()
    result={'status':'PASS','event_records':len(events),'inference_records':len(inference),'signal_only_windows':windows,
            'eligible_reference_views_not_independent_people':views,'reference_window_sum_not_unique_windows':view_windows,'files_hashed':len(checked)}
    print(json.dumps(result,indent=2));return result


if __name__=='__main__':verify()

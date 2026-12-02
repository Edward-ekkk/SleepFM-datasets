"""Validate the final remaining-source release and hydrated LFS payloads."""
from pathlib import Path
from collections import Counter
import argparse,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import rows,sha,require,relative_path,strict_starts
from experiment_ready.remaining_v1.reader import RemainingWindowDataset,PROTOCOL


def verify(include_native_auxiliary=False):
    folder=Path(__file__).resolve().parent;root=folder.parents[1]
    def read(p):return json.loads((folder/p).read_text(encoding='utf-8'))
    admission=read('admission.json');checked={}
    require(admission['status']=='FINAL' and admission['protocol']==PROTOCOL,'FINAL_ADMISSION_REQUIRED')
    def check(p,h):
        if p not in checked:checked[p]=sha(relative_path(root,p))
        require(checked[p]==h,'HASH_MISMATCH:'+p)
    for p,h in admission['registry_hashes'].items():check(p,h)
    for e in admission['admission_evidence']:check(e['path'],e['sha256'])
    math=read('evidence/actual_current_math_validation.json');cpu=read('evidence/actual_current_cpu_validation.json')
    require(math['status']==cpu['status']=='PASS' and cpu['admission_sha256']==sha(folder/'admission.json'),'ACTUAL_CURRENT_PROOFS_REQUIRED')
    for proof in [math,cpu]:
        require(proof['source_records_sha256']==sha(folder/'source_records.jsonl'),'SOURCE_PROOF_CHANGED')
        for p,h in proof['adapter_source_sha256'].items():require(sha(folder/p)==h,'VALIDATED_CODE_CHANGED:'+p)
    require(cpu['parameters']==84082 and cpu['actual_inference_label_guard_passed'],'ACTUAL_CURRENT_MODEL_GUARD_REQUIRED')
    binding=read('evidence/published_dedup_algorithm_binding.json')
    require(binding['status']=='PASS' and sha(folder/'dedup_algorithm.py')==binding['published_algorithm_sha256'],'DUPLICATE_ALGORITHM_CHANGED')
    check(admission['payload_manifest_path'],admission['payload_manifest_sha256']);payloads=rows(folder/'payloads.jsonl')
    require(len({p['path'] for p in payloads})==len(payloads),'DUPLICATE_PAYLOAD_PATH')
    for p in payloads:
        check(p['path'],p['sha256']);require(relative_path(root,p['path']).stat().st_size==p['bytes'],'PAYLOAD_SIZE_CHANGED')
    allrows=rows(folder/'all_records.jsonl');events=rows(folder/'registry.jsonl');inference=rows(folder/'inference_registry.jsonl');inventory=rows(folder/'inventory_records.jsonl')
    require(len(allrows)==90 and len({(r['dataset_id'],r['record_id']) for r in allrows})==90,'ALL90_CANDIDATES_REQUIRED')
    require(len(inventory)==1283 and len({(r['dataset_id'],r['record_id']) for r in inventory})==1283 and all(r['review_state']=='FINAL' for r in inventory),'ALL1283_FINAL_DECISIONS_REQUIRED')
    inv=read('evidence/all_remaining_inventory.json');require(Counter(r['dataset_id'] for r in inventory)==inv['source_counts'],'ALL10_SOURCE_COUNTS_REQUIRED')
    require(events==[r for r in allrows if r['event_training_ready']] and inference==[r for r in allrows if r['inference_ready']],'REGISTRY_SUBSET_CHANGED')
    require(rows(folder/'held_from_supervision.jsonl')==[r for r in allrows if not r['event_training_ready']],'HOLD_COMPLEMENT_CHANGED')
    require({(r['dataset_id'],r['record_id']) for r in cpu['records']}=={(r['dataset_id'],r['record_id']) for r in inference},'CPU_RECORD_COVERAGE_CHANGED')
    decisions={(r['dataset_id'],r['record_id']):r for r in inventory};windows=supervised=0
    for r in allrows:
        require(r['registry_state']=='FINAL' and all(type(r[k]) is bool for k in ['inference_ready','event_training_ready','manual_sleep_reference_ready']),'TYPED_FINAL_REQUIRED')
        require(not r['manual_sleep_reference_ready'],'NO_NEW_ADMITTED_SLEEP_CLOCK')
        v=decisions[(r['dataset_id'],r['record_id'])]
        require(v['current_inference_ready']==r['inference_ready'] and v['current_event_ready']==r['event_training_ready'],'INVENTORY_DECISION_MISMATCH')
        if not r['inference_ready']:continue
        d=r['duplicate_review'];require(d['signal_screen_complete'] and not d['unresolved_candidate'] and not d['verified_existing_overlap'] and d['admission']=='PASS','DUPLICATE_REVIEW_HOLD')
        with np.load(relative_path(root,r['signal_path']),allow_pickle=False) as z:expected,_=strict_starts(z['signal_valid_1s'],z['x'])
        with np.load(relative_path(root,r['plan_path']),allow_pickle=False) as z:
            require(np.array_equal(expected,z['input_starts_seconds']) and len(expected)==r['strict_inference_windows'],'SIGNAL_PLAN_CHANGED');windows+=len(expected)
            for ref in r['references']:
                p=ref['array_prefix'];y=z[p+'respiratory_target'];known=z[p+'center_event_all_known']
                require(y.shape==(len(expected),) and np.isin(y,[-1,0,1]).all() and np.array_equal(y>=0,known),'TARGET_MASK_CHANGED')
                require(int(known.sum())==ref['supervised_windows'] and [int((y==c).sum()) for c in [0,1]]==ref['class_counts'],'TARGET_COUNTS_CHANGED')
                require((z[p+'center_manual_sleep_1s']==-1).all() and not z[p+'center_manual_sleep_known'].any(),'SLEEP_LABELS_MUST_STAY_UNKNOWN')
                if r['event_training_ready']:supervised+=int(known.sum())
    require(windows==admission['counts']['signal_only_windows'] and supervised==admission['counts']['supervised_windows'],'WINDOW_TOTAL_CHANGED')
    for ds in sorted({r['dataset_id'] for r in inference}):
        selected=[r for r in inference if r['dataset_id']==ds];people=list(dict.fromkeys(r['person_group_id'] for r in selected))
        data=RemainingWindowDataset(folder/'inference_registry.jsonl',dataset_id=ds,person_ids=people,mode='inference',domain=selected[0]['required_domain']);data.close()
    aux=read('auxiliary_manifest.json');proof=read('evidence/native_auxiliary_reader_validation.json')
    require(proof['status']=='PASS' and proof['source_inventory_proof_sha256']==sha(folder/'evidence/all_remaining_inventory.json'),'NATIVE_READER_PROOF_REQUIRED')
    for p,h in proof['source_sha256'].items():require(sha(folder/p)==h,'NATIVE_READER_SOURCE_CHANGED:'+p)
    require(Counter(r['dataset_id'] for r in rows(folder/'auxiliary_registry.jsonl'))==aux['counts_by_dataset'],'AUXILIARY_COUNTS_CHANGED')
    if include_native_auxiliary:
        for p,h in aux['source_file_sha256'].items():check(p,h)
    result={'status':'PASS','remaining_datasets':10,'final_record_or_segment_decisions':1283,'event_records':len(events),'inference_records':len(inference),
      'inference_windows':windows,'supervised_windows':supervised,'native_auxiliary_records_or_segments':sum(aux['counts_by_dataset'].values()),
      'native_auxiliary_sources_hashed':include_native_auxiliary,'files_hashed':len(checked),'admission_sha256':sha(folder/'admission.json')}
    print(json.dumps(result,indent=2));return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--include-native-auxiliary',action='store_true');a=p.parse_args();verify(a.include_native_auxiliary)

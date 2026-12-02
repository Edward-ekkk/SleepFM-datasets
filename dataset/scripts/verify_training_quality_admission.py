"""Fail closed unless the active training index binds the stricter record selection."""
from pathlib import Path
import hashlib,json
import importlib.util

def read(path):return json.loads(path.read_text(encoding='utf-8'))
def rows(path):return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def bound(root,relative,digest):
    p=(root/relative).resolve();assert p.is_relative_to(root.resolve()),'REVISION_PATH_OUTSIDE_ROOT'
    assert sha(p)==digest,('REVISION_FILE_CHANGED',relative)
    return p

def apply_adaptation_revisions(root,folder,admission,allowed,metrics):
    """Overlay verified alternate measurements without creating new original IDs."""
    if 'ADAPTATION_REVISIONS.json' not in admission['files_sha256']:return
    revisions=read(folder/'ADAPTATION_REVISIONS.json')
    assert revisions['schema']=='held_original_adaptation_revisions_v1'
    assert revisions['initial_metrics_sha256']==sha(folder/'ALL_RECORD_METRICS.jsonl')
    assert revisions['policy_sha256']==sha(folder/'POLICY.json')
    history=bound(folder,revisions['history_manifest'],revisions['history_manifest_sha256'])
    for name,digest in read(history)['files_sha256'].items():bound(history.parent,name,digest)
    assert read(history)['original_metrics_sha256']==revisions['initial_metrics_sha256']
    assert sha(folder/'reader.py')==read(history.parent/'READER_VERIFICATION.json')['reader_sha256'],'RECHECK_ORIGINAL_READERS_IF_IMPLEMENTATION_CHANGES'
    changed=set()
    spec=importlib.util.spec_from_file_location('_verified_quality_audit',folder/'audit.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    for rev in revisions['revisions']:
        assert rev['status']=='FINAL_VERIFIED_ADAPTATION' and rev['new_canonical_originals']==0
        b=bound(root,rev['source_admission'],rev['source_admission_sha256']).parent
        for name,digest in rev['files_sha256'].items():bound(b,name,digest)
        a=read(b/'admission.json');assert a['status']=='FINAL' and a['new_canonical_acquisitions']==0
        assert a['required_training_policy']==admission['policy_id']
        assert sha(b/'registry.jsonl') in a['registry_hashes'].values()
        for item in a['admission_evidence']:bound(root,item['path'],item['sha256'])
        lineage=read(b/'original_held_recovery_lineage.json')
        assert lineage['initial_metric_sha256']==revisions['initial_metrics_sha256']
        assert lineage['policy_sha256']==revisions['policy_sha256']
        old={r['record_id']:r for r in lineage['records']}
        native=rows(b/'native_source_validation.jsonl')
        current=rows(b/'actual_CURRENT_candidate_validation.jsonl')
        assert all(r['all_targets_equal_actual_CURRENT'] for r in current)
        review=read(b/'duplicate_review.json')
        assert review['status']=='COMPLETE_DUPLICATE_REVIEW_NOT_FINAL_ADMISSION'
        decisions={r['record_id']:r for r in review['record_decisions']}
        reader=read(b/'final_reader_CPU_validation.json')
        assert reader['status']=='PASS' and reader['all_windows_checked']
        assert reader['admission_sha256']==sha(b/'admission.json') and reader['reader_sha256']==sha(b/'reader.py')==a['reader_sha256']
        checked={r['record_id']:r for r in reader['records']}
        publication=read(b/'publication_verification.json')
        assert publication['status']=='PASS' and publication['anonymous'] and not publication['account_credentials_used']
        published={r['path']:r for r in publication['files']}
        for r in rows(b/'payloads.jsonl'):
            p=published['dataset/'+r['path']]
            assert p['sha256']==r['sha256'] and p['bytes']==r['bytes']
        for name in rev['files_sha256']:
            if name=='publication_verification.json':continue
            p=published['dataset/'+b.relative_to(root).as_posix()+'/'+name]
            assert p['sha256']==sha(b/name)
        newrows=rows(b/'registry.jsonl');newmetrics=rows(b/'training_quality_metrics.jsonl')
        replacements={r['record_key']:r for r in newmetrics}
        assert len(replacements)==len(newmetrics)==len(newrows)==rev['records']
        assert {r['record_id'] for r in newrows}==set(old)==set(checked)=={r['record_id'] for r in current}
        for r in newrows:
            key=r['dataset_id']+':'+r.get('canonical_record_id',r['record_id'])
            assert key in allowed and key in metrics and key not in changed,'UNKNOWN_OR_REPEATED_CANONICAL_REVISION'
            assert not metrics[key]['training_ready_v2'],'ADAPTATION_MUST_REPLACE_PREVIOUSLY_HELD_ORIGINAL'
            prior=old[r['record_id']];assert prior['old_metric']==metrics[key]
            assert prior['old_record']==allowed[key],'ORIGINAL_SOURCE_LINEAGE_CHANGED'
            assert r['source_files']==allowed[key]['source_files']
            assert r['source_identity_grouping']==allowed[key]['source_identity_grouping']
            assert r['person_group_id']==allowed[key]['person_group_id']
            assert r['source_intervals_sha256']==allowed[key]['source_intervals_sha256']
            prior_refs=[v['reference'] for v in allowed[key]['references']]
            new_refs=[v['reference'] for v in r['references']]
            aliases=rev.get('reference_name_aliases',{})
            if prior_refs!=new_refs:
                alias=aliases[key]
                assert prior_refs==[alias['original_reference']] and new_refs==[alias['source_reader_reference']]
            assert r['flow_modality']=='Thermistor' and r['registry_state']=='FINAL' and r['event_training_ready']
            assert r['recovery_lineage']['same_original_source_files'] and r['recovery_lineage']['all_manual_labels_and_intervals_equal_frozen_original']
            assert r['recovery_lineage']['original_pressure_audit_sha256']==allowed[key]['native_audit_sha256']
            assert not r['recovery_lineage']['new_original_acquisition']
            d=decisions[r['record_id']];assert d['duplicate_review']=='PASS' and not d['unresolved_candidate']
            assert r['duplicate_review']==d and checked[r['record_id']]['status']=='PASS'
            # The native proof is serialized as a row; the full-file hash is bound above.
            proof=next(n for n in native if n['record_id']==r['record_id'])
            old_evidence=next(e for e in allowed[key]['admission_evidence'] if e['path'].endswith('native_source_validation.jsonl'))
            old_native=next(n for n in rows(bound(root,old_evidence['path'],old_evidence['sha256'])) if n['record_id']==r['record_id'])
            for name in ['event_masks32.npz','native_intervals.jsonl']:
                assert proof['derived_payload_sha256'][name]==old_native['derived_payload_sha256'][name],'ORIGINAL_MANUAL_MASK_OR_INTERVALS_CHANGED'
            assert proof.get('channel_failure_reference_policy')==old_native.get('channel_failure_reference_policy')
            if prior_refs!=new_refs:
                assert alias['event_masks32_sha256']==proof['derived_payload_sha256']['event_masks32.npz']
                assert alias['channel_failure_reference_policy']==proof['channel_failure_reference_policy']
            assert proof['all_official_MD5_and_sizes_pass'] and proof['all_segment_clocks_exact_contiguous'] and proof['independent_pyedflib_probe_pass']
            assert proof['flow_modality']=='Thermistor' and proof['native_positive_events']>0
            assert not proof['automatically_cleaned_RML_used_as_gold']
            entry=dict(record=r,batch=b.name,source_registry=(b/'registry.jsonl').relative_to(root).as_posix(),source_registry_sha256=sha(b/'registry.jsonl'),source_admission_sha256=sha(b/'admission.json'))
            actual=audit.metrics(entry,root/r['plan_path'],read(folder/'POLICY.json'))
            actual['source_reader_sha256']=sha(b/'reader.py')
            assert replacements[key]==actual and actual['training_ready_v2'],'REVISION_METRICS_NOT_REPRODUCIBLE'
            assert checked[r['record_id']]['all_supervised_windows_checked']==actual['supervised_windows']
            allowed[key]=r;metrics[key]=actual;changed.add(key)
    assert len(changed)==revisions['recovered_original_records']

def verify_training_quality_admission(root):
    root=Path(root);index=read(root/'experiment_ready/EXPERIMENT_INDEX.json')
    assert index['schema']=='active_training_index_v2','OLD_ONE_WINDOW_INDEX_NOT_ACCEPTED'
    folder=root/'experiment_ready/training_ready_v2';admission=read(folder/'admission.json')
    assert admission['status']=='FINAL_TRAINING_V2'
    assert sha(folder/'admission.json')==index['active_training_admission_sha256']
    for name,digest in admission['files_sha256'].items():
        path=(folder/name).resolve();assert path.is_relative_to(folder.resolve())
        assert sha(path)==digest,('V2_FILE_CHANGED',name)
    verification=read(folder/'READER_VERIFICATION.json')
    assert verification['status']=='PASS' and verification['accepted_records_exercised']==admission['records']
    policy=read(folder/'POLICY.json');assert policy['policy_id']=='training_ready_v2_4h_80_80'
    assert policy['minimum_unique_supervised_target_seconds']==14400 and policy['minimum_supervised_windows']==1440
    assert policy['minimum_signal_window_coverage']==0.8 and policy['minimum_known_label_fraction_of_signal_windows']==0.8
    source=read(folder/'source_technical_index.json');allowed={}
    for batch in source['batches']:
        b=root/'experiment_ready'/batch['folder'];a=read(b/'admission.json')
        assert a['status']=='FINAL' and sha(b/'admission.json')==batch['admission_sha256']
        reg=root/'experiment_ready'/batch['event_registry'];assert sha(reg) in a['registry_hashes'].values()
        if batch.get('publication_verification_sha256'):
            assert sha(b/'publication_verification.json')==batch['publication_verification_sha256']
        for r in rows(reg):
            key=r['dataset_id']+':'+r.get('canonical_record_id',r['record_id']);assert key not in allowed
            assert r['event_training_ready'] and r['registry_state']=='FINAL'
            allowed[key]=r
    selected=rows(folder/'registry.jsonl');keys=set();signals=set()
    metrics={r['record_key']:r for r in rows(folder/'ALL_RECORD_METRICS.jsonl')}
    apply_adaptation_revisions(root,folder,admission,allowed,metrics)
    for r in selected:
        assert r['record_key'] in allowed and r['record_key'] not in keys and r['source_signal_sha256'] not in signals
        keys.add(r['record_key']);signals.add(r['source_signal_sha256'])
        assert all(r[k]==v for k,v in metrics[r['record_key']].items()),'METRICS_SELECTION_CHANGED'
        assert r['training_ready_v2'] and not r['rejection_reasons'] and r['dataset_id']!='neonatal_robin'
        assert r['unique_supervised_target_seconds']>=14400 and r['supervised_windows']>=1440
        assert r['signal_valid_windows']*5>=r['geometric_windows']*4
        assert r['supervised_windows']*5>=r['signal_valid_windows']*4
        assert sha(root/Path(r['source_registry']).parent/'reader.py')==r['source_reader_sha256']
    assert len(selected)==admission['records']==index['total_event_records_not_independent_people']
    exercised={r['record_key']:r for r in verification['records']}
    assert len(exercised)==len(verification['records']) and set(exercised)==keys
    for r in selected:
        proof=exercised[r['record_key']]
        assert proof['status']=='PASS' and proof['windows']==r['supervised_windows']
        assert proof['class_counts']==[r['negative_windows'],r['positive_windows']]
    if 'ADAPTATION_REVISIONS.json' in admission['files_sha256']:
        oldproof=read(bound(folder,verification['initial_proof_path'],verification['initial_proof_sha256']))
        newproof=read(bound(folder,verification['fresh_proof_path'],verification['fresh_proof_sha256']))
        assert oldproof['status']==newproof['status']=='PASS'
        assert oldproof['reader_sha256']==newproof['reader_sha256']==sha(folder/'reader.py')
        assert newproof['registry_sha256']==sha(folder/'registry.jsonl')
        assert newproof['all_active_held_records_rejected'] and newproof['wrong_domain_rejected']
        assert verification['records']==oldproof['records']+newproof['records']
    assert set(metrics)==set(allowed) and keys=={k for k,r in metrics.items() if r['training_ready_v2']}
    held=rows(folder/'held_records.jsonl')
    assert {r['record_key'] for r in held}==set(metrics)-keys and len(held)==len(metrics)-len(keys)
    assert all(r==metrics[r['record_key']] for r in held),'HELD_METRICS_CHANGED'
    if 'ADAPTATION_REVISIONS.json' in admission['files_sha256']:assert newproof['held_records_checked']==len(held)
    return index,selected

if __name__=='__main__':
    index,selected=verify_training_quality_admission(Path(__file__).resolve().parents[1])
    print(json.dumps({'status':'PASS','training_ready_records':len(selected),'remaining_to_2000':max(0,2000-len(selected))}))

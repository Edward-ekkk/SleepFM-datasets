"""Fail closed unless the active training index binds the stricter record selection."""
from pathlib import Path
import hashlib,json

def read(path):return json.loads(path.read_text(encoding='utf-8'))
def rows(path):return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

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
    assert set(metrics)==set(allowed) and keys=={k for k,r in metrics.items() if r['training_ready_v2']}
    return index,selected

if __name__=='__main__':
    index,selected=verify_training_quality_admission(Path(__file__).resolve().parents[1])
    print(json.dumps({'status':'PASS','training_ready_records':len(selected),'remaining_to_2000':max(0,2000-len(selected))}))

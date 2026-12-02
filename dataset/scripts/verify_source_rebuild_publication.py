"""Validate final source-only publication without substituting a fake LFS receipt."""
from pathlib import Path
import hashlib,json

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf8').splitlines() if s.strip()]
def relative(root,name):
    p=(root/name).resolve();assert p.is_relative_to(root.resolve()),'PUBLICATION_PATH_ESCAPE'
    return p

def verify_source_rebuild_publication(root,folder,batch):
    a=read(folder/'admission.json');p=read(folder/'publication_verification.json')
    assert a['status']=='FINAL' and a['protocol']=='event2000_source_rebuild_window_v1'
    assert a['publication_mode']==p['publication_mode']=='official_source_rebuild_private_cache'
    assert a['public_raw_or_transformed_timeseries_redistribution_permitted'] is False
    assert p['status']=='PASS' and p['public_timeseries_payload_count']==0
    assert p['published_metadata_commit'] and p['independent_connector_admission_blob_verified']
    assert p['independent_connector_admission_git_blob_sha']
    assert p['full_official_source_archive_verified'] and p['all_selected_payloads_independently_rebuilt_sha256_identical']
    assert p['all_public_metadata_git_blobs_verified']
    assert p['admission_sha256']==sha(folder/'admission.json')==batch['admission_sha256']
    assert sha(folder/'publication_verification.json')==batch['publication_verification_sha256']
    assert p['published_metadata_commit']==batch['published_metadata_commit']
    for name,digest in p['verification_files_sha256'].items():assert sha(relative(folder,name))==digest
    payload_manifest=relative(root,a['payload_manifest_path'])
    assert sha(payload_manifest)==a['payload_manifest_sha256']
    payloads=rows(payload_manifest);records=rows(folder/'registry.jsonl')
    assert len(records)==a['counts']['event_records']==batch['event_records']
    assert len(payloads)==len({v['path'] for v in payloads})==3*len(records)
    assert all(not relative(root,v['path']).exists() for v in payloads),'LICENSED_PAYLOAD_PRESENT_IN_PUBLIC_CHECKOUT'
    for name,digest in a['registry_hashes'].items():assert sha(relative(root,name))==digest
    for e in a['admission_evidence']:assert sha(relative(root,e['path']))==e['sha256']
    code=folder/'rebuild_code';assert sha(code/'CODE_SHA256.json')==a['rebuild_code_manifest_sha256']
    for name,digest in read(code/'CODE_SHA256.json').items():assert sha(relative(code,name))==digest
    assert sha(folder/'rebuild.py')==a['rebuild_entrypoint_sha256']
    assert sha(folder/'reader.py')==a['reader_sha256']
    cpu=read(folder/'final_reader_CPU_validation.json');rebuilt=read(folder/'independent_rebuild_verification.json')
    assert cpu['status']==rebuilt['status']=='PASS'
    assert cpu['admission_sha256']==rebuilt['admission_sha256']==sha(folder/'admission.json')
    assert cpu['private_payload_backend_used'] and cpu['all_windows_checked'] and cpu['fresh_parameters']==84082
    assert not cpu['training_performed'] and not cpu['checkpoint_loaded'] and not cpu['GPU_used']
    assert cpu['reader_sha256']==a['reader_sha256'] and cpu['all_latest_admitted_public_records_in_frozen_screen']
    assert rebuilt['all_original_archives_verified'] and rebuilt['all_selected_payloads_rebuilt_sha256_identical']
    assert rebuilt['official_archive_sha256']==a['official_archive_sha256']
    assert rebuilt['payload_manifest_sha256']==a['payload_manifest_sha256']
    assert rebuilt['rebuild_code_manifest_sha256']==a['rebuild_code_manifest_sha256']
    assert rebuilt['entrypoint_sha256']==a['rebuild_entrypoint_sha256']
    assert not rebuilt['raw_or_transformed_timeseries_published']
    selected={r['record_id'] for r in records}
    assert selected=={r['record_id'] for r in cpu['records']}=={r['record_id'] for r in rebuilt['records']}
    assert all(r['status']=='PASS' for r in cpu['records'])
    assert all(r['status']=='ALL_THREE_PAYLOADS_REBUILT_SHA256_IDENTICAL' for r in rebuilt['records'])
    return dict(status='PASS',records=len(records),publication_mode=a['publication_mode'])

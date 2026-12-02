"""Bind legacy release proofs to complete and selected official source manifests.

Legacy groups cover 18 originals; the running builder may cover a smaller,
immutable selection. Comparing their manifest hashes directly is incorrect.
Every selected path, byte length and publisher MD5 must instead match the full
manifest, and each admitted native proof must contain the entire selected night.
"""
from pathlib import PurePosixPath
import json
from check_event2000_current_candidate import sha


def read_rows(path):
    values=[json.loads(s) for s in path.read_text().splitlines() if s.strip()]
    result={r['path']:r for r in values}
    assert len(result)==len(values),'DUPLICATE_SOURCE_PATH'
    return result


def validate_manifest_binding(args,grouping,batch):
    proof=batch['candidate_code_proof'];version=proof['source_version']
    assert version in ['V1','V2'] and grouping['source_version']==version
    assert sha(args.legacy_source_manifest)==proof['official_source_manifest']
    assert sha(args.grouping_source_manifest)==grouping['official_manifest_sha256']
    full=read_rows(args.grouping_source_manifest);selected=read_rows(args.legacy_source_manifest)
    assert full and selected and set(selected)<=set(full)
    assert all(p.startswith('/'+version+'/') for p in full)
    for path,row in selected.items():
        assert (row['official_md5'],row['bytes'])==(full[path]['official_md5'],full[path]['bytes']),'SELECTED_SOURCE_DIFFERS_FROM_FULL_MANIFEST'
    originals={PurePosixPath(p).stem for p in full if p.endswith('.rml')}
    assert len(originals)==grouping['original_RML_files_verified']==18
    assert originals=={r['record_id'] for r in grouping['records']}
    assert grouping['previous_V3_originals_compared']==287
    assert not grouping['legacy_records_overlapping_previous_groups']
    assert not grouping['legacy_records_with_demographic_inconsistency']
    assert not grouping['legacy_records_without_usable_source_identifiers']
    audit=json.loads(args.container_reviews.read_text())
    assert audit['status']=='PASS' and audit['protected_source_ids_hashes_or_paths_exported'] is False
    assert audit['reference_original_EDF_records']==8020
    assert audit['reference_cohort_counts']=={'shhs1':5474,'shhs2':2546}
    reviews={r['record_id']:r for r in audit['records']}
    assert len(reviews)==len(audit['records'])
    return selected,reviews


def validate_record_binding(record,native,receipt,batch,selected,reviews):
    rid=record['record_id'];version=batch['candidate_code_proof']['source_version']
    assert receipt['build_code_proof']==batch['candidate_code_proof']
    assert record['official_source_version']==native['official_source_version']==version
    expected={p:r for p,r in selected.items() if
              (p.endswith('.edf') and PurePosixPath(p).parent.name==rid) or
              (p.endswith('.rml') and PurePosixPath(p).stem==rid)}
    actual={f['source_path']:f for f in native['source_files']}
    assert len(actual)==len(native['source_files']) and set(actual)==set(expected)
    assert any(p.endswith('.edf') for p in actual)
    for path,row in actual.items():
        assert (row['official_md5'],row['bytes'])==(expected[path]['official_md5'],expected[path]['bytes'])
    assert record['source_files']==native['source_files']
    review=reviews[rid]
    assert review['status']=='PASS' and review['native_audit_sha256']==receipt['native_audit_sha256']
    assert review['exact_container_matches']==0
    assert review['candidate_native_EDF_containers']==sum(p.endswith('.edf') for p in actual)

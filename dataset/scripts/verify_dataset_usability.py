"""Check task counts against actual registries/results and immutable audit inputs."""
import collections
import json
from audit_dataset_usability import CAT, DATA, DEMO, EVENT, EXP, LABELS, MODEL, NATIVE_FOUR, NON_WAVEFORM, OTHER_MODEL, OUT, REPO, dump, read, sha


def main():
    document = read(OUT / 'DATASET_USABILITY.json'); summary = document['summary']; rows = document['sources']
    by = {r['source_id']: r for r in rows}; assert len(by) == len(rows) == 67
    expected = {**{s: 'adult_event_model_evaluation' for s in EVENT},
                **{s: 'other_model_inference' for s in OTHER_MODEL},
                **{s: 'native_four_not_model_adapted' for s in NATIVE_FOUR},
                **{s: 'tables_or_derived_only' for s in NON_WAVEFORM}, **{s: 'example_only' for s in DEMO}}
    assert dict(collections.Counter(r['category'] for r in rows)) == summary['categories']
    for sid, group in expected.items(): assert by[sid]['category'] == group
    assert sum(r['existing_frozen_model_result'] for r in rows) == 12
    assert sum(r['historical_inference_registry_rows'] for r in rows) == 1613
    assert sum(r['historical_event_registry_rows'] for r in rows) == 1475
    assert sum(r['historical_quality_candidate_rows'] for r in rows) == 1108
    assert sum(r['public_payload_manifest_present'] for r in rows) == 56
    assert all(not r['strict_training_final_admission'] for r in rows)
    assert all(not any(r['historical_registry_exact_id_duplicates'].values()) for r in rows)
    for p, expected_file in read(OUT / 'EVIDENCE_BINDINGS.json')['files'].items():
        file = REPO / p
        assert file.stat().st_size == expected_file['bytes'] and sha(file) == expected_file['sha256'], p
    for row in rows:
        base = DATA / 'partially_compatible' / row['folder_id']
        assert read(base / 'USABILITY.json') == row
        assert (base / 'README.md').read_text('utf8').count('<!-- task-usability-current -->') == 1
        for path in row['native_reader_paths']: assert (REPO / path).is_file(), path
        if row['existing_frozen_model_result']: assert row['native_reader_paths']
    other = read(MODEL / 'ahi_by_night/other_sources.json')
    for sid in OTHER_MODEL | {'UCDDB', 'OSASUD', 'PSG_IPA'}:
        observed = other['input_and_output'][sid]
        assert observed['input_nights'] == by[sid]['historical_inference_registry_rows']
        assert 0 < observed['model_output_nights'] <= observed['input_nights']
    assert read(MODEL / 'ahi_by_night/spain.json')['paired_predicted'] == 32
    assert read(MODEL / 'ahi_by_night/mgh.json')['registered_signal_nights'] == 993
    assert read(MODEL / 'ahi_by_night/india.json')['prediction_available'] == {'pressure': 88, 'thermal': 88}
    athens = read(MODEL / 'ahi_by_night/athens.json')
    assert athens['paired_evaluable'] == 249 and athens['roster'] == 270
    assert by['PSG_AUDIO']['historical_inference_registry_rows'] == 283  # includes other published versions; not all in the270-night comparison
    for name, count in [('ucddb/results.json', 25), ('osasud/results.json', 30), ('ipa/results.json', 5)]:
        result = read(MODEL / name)
        assert len(result['records']) == count
    gate = EXP / 'training_ready_v2/admission.json'
    assert sha(gate) == summary['training_admission_sha256_unchanged']
    assert read(gate)['status'] == 'HOLD_FINAL_VALIDATION_PENDING'
    payload = read(OUT / 'PAYLOAD_LOCAL_INTEGRITY.json')
    assert len(payload['files']) == 6754
    assert dict(collections.Counter(x['local_status'] for x in payload['files'])) == summary['public_local_integrity_counts']
    assert summary['private_local_integrity_counts'] == {'BODY_SHA256_OK': 140}
    result = {'status': 'PASS', 'sources': 67, 'source_readme_annotations_checked': 67,
              'actual_model_inference_sources': 12, 'adult_event_comparison_sources': 7,
              'public_manifest_source_overlap_corrected': '55 in original66 +1 derived source =56 public manifests',
              'historical_registry_counts_reconciled': [1613, 1475, 1108],
              'bound_evidence_files_unchanged': len(read(OUT / 'EVIDENCE_BINDINGS.json')['files']),
              'training_gate_unchanged': True,
              'scope': 'Evidence, task classification, registry/result crosschecks and documentation. Local body hashes are bound in separate integrity receipts; no new inference or universal cohort dedup.'}
    dump(OUT / 'VERIFICATION.json', result)
    print(json.dumps(result), flush=True)


if __name__ == '__main__': main()

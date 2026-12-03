"""Fail-closed acquisition preflight. Does not download or admit any record."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def bound_evidence(value, root):
    if not isinstance(value, dict):
        return False
    try:
        path = (root / value['path']).resolve()
        path.relative_to(root.resolve())
        return (bool(value.get('scope', '').strip()) and path.is_file()
                and hashlib.sha256(path.read_bytes()).hexdigest() == value['sha256'])
    except (KeyError, ValueError, OSError, TypeError):
        return False

def evaluate(candidate, action, root, policy):
    reasons = []
    control = candidate.get('search_control', {})
    if action not in ('sample', 'bulk'):
        return {'allowed': False, 'reasons': ['UNSUPPORTED_ACTION']}
    if control.get('stage') not in ('SOURCE_CONFIRMED', 'SAMPLE_PASSED'):
        reasons.append('SOURCE_NOT_CONFIRMED_OR_PARKED')
    if candidate.get('is_known_alias') is not False:
        reasons.append('ORIGINAL_SOURCE_IDENTITY_NOT_CONFIRMED')
    checks = candidate.get('source_checks', {})
    for key in policy['source_checks']:
        check = checks.get(key, {})
        if check.get('status') != 'PASS' or not bound_evidence(check.get('evidence'), root):
            reasons.append('SOURCE_CHECK:' + key)
    for kind in ('primary_release_documentation', 'release_file_manifest'):
        if not bound_evidence(candidate.get(kind), root):
            reasons.append('MISSING_BOUND:' + kind)
    if not candidate.get('signal_files') or not candidate.get('annotation_files'):
        reasons.append('NO_NAMED_SIGNAL_ANNOTATION_FILES')
    if action == 'sample':
        selected = candidate.get('planned_sample_record_ids', [])
        if not selected or len(selected) != len(set(selected)) or len(selected) > policy['initial_sample_limit']:
            reasons.append('INVALID_BOUNDED_SAMPLE_PLAN')
        if not candidate.get('sample_selection_rationale'):
            reasons.append('MISSING_SAMPLE_SELECTION_RATIONALE')
    else:
        samples = candidate.get('validated_samples', [])
        ids = [x.get('record_id') for x in samples]
        if not ids or None in ids or len(ids) != len(set(ids)) or len(ids) > policy['initial_sample_limit']:
            reasons.append('INVALID_VALIDATED_SAMPLE_SET')
        if not candidate.get('sample_selection_rationale') or set(ids) != set(candidate.get('planned_sample_record_ids', [])):
            reasons.append('SAMPLES_NOT_BOUND_TO_PREDECLARED_PLAN')
        if control.get('stage') != 'SAMPLE_PASSED':
            reasons.append('NATIVE_SAMPLE_GATE_NOT_PASSED')
        for sample in samples:
            for key in policy['sample_checks']:
                check = sample.get('checks', {}).get(key, {})
                if check.get('status') != 'PASS' or not bound_evidence(check.get('evidence'), root):
                    reasons.append('SAMPLE_CHECK:' + str(sample.get('record_id')) + ':' + key)
        sampled_strata = {x.get('stratum') for x in samples if x.get('stratum')}
        requested = set(candidate.get('requested_bulk_strata', []))
        if not requested or not requested <= sampled_strata:
            reasons.append('UNVALIDATED_BULK_STRATUM')
        count = candidate.get('requested_bulk_records')
        if type(count) is not int or not 1 <= count <= policy['bulk_batch_limit']:
            reasons.append('INVALID_BULK_BATCH_SIZE')
    return {'allowed': not reasons, 'action': action, 'reasons': reasons,
            'training_admission_granted': False, 'new_record_credit': 0}

def main():
    p = argparse.ArgumentParser()
    p.add_argument('candidate', type=Path)
    p.add_argument('--action', required=True, choices=['sample', 'bulk'])
    p.add_argument('--evidence-root', required=True, type=Path)
    args = p.parse_args()
    policy = json.loads((HERE / 'SEARCH_POLICY.json').read_bytes())
    result = evaluate(json.loads(args.candidate.read_bytes()), args.action, args.evidence_root, policy)
    print(json.dumps(result))
    raise SystemExit(0 if result['allowed'] else 2)

if __name__ == '__main__':
    main()

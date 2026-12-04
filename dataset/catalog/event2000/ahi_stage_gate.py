"""Verify an AHI and staging source or pilot before obtaining more native nights."""

import argparse
import json
from pathlib import Path

from search_gate import bound_evidence, evaluate as evaluate_bound_files


def coverage_matches_receipt(night, root):
    ref = night.get('checks', {}).get('signal_window_coverage', {}).get('evidence')
    if not bound_evidence(ref, root):
        return False
    try:
        payload = json.loads((root / ref['path']).read_bytes())
        records = payload if isinstance(payload, list) else payload.get('results', [payload])
        matched = [r for r in records if r.get('record_id', r.get('id')) == night.get('record_id')]
        if len(matched) != 1:
            return False
        measured = matched[0].get('signal_window_coverage')
        return type(measured) in (float, int) and measured == night.get('signal_window_coverage')
    except (AttributeError, TypeError, ValueError, OSError):
        return False


def evaluate(candidate, action, root, policy):
    track = policy['independent_acquisition_tracks']['whole_night_ahi_and_sleep_stages']
    profile = {**policy, 'source_checks': track['checks'], 'sample_checks': track['sample_checks']}
    ahi_files = candidate.get('whole_night_ahi_files', [])
    stage_files = candidate.get('synchronized_stage_files', [])
    release = {**candidate, 'annotation_files': list(ahi_files) + list(stage_files)}
    result = evaluate_bound_files(release, action, root, profile)
    if not ahi_files:
        result['reasons'].append('MISSING_OFFICIAL_WHOLE_NIGHT_AHI_FILE')
    if not stage_files:
        result['reasons'].append('MISSING_SYNCHRONIZED_STAGE_FILE')
    if action == 'bulk':
        for night in candidate.get('validated_samples', []):
            coverage = night.get('signal_window_coverage')
            if type(coverage) not in (float, int) or not track['minimum_signal_window_coverage'] <= coverage <= 1:
                result['reasons'].append('INVALID_NATIVE_QUARTET_WINDOW_COVERAGE:' + str(night.get('record_id')))
            elif not coverage_matches_receipt(night, root):
                result['reasons'].append('UNVERIFIED_COVERAGE_FOR_ORIGINAL_NIGHT:' + str(night.get('record_id')))
    result['allowed'] = not result['reasons']
    result['track'] = 'whole_night_ahi_and_sleep_stages'
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--action', choices=['sample', 'bulk'], required=True)
    parser.add_argument('--evidence-root', type=Path, required=True)
    args = parser.parse_args()
    policy = json.loads(Path(__file__).with_name('SEARCH_POLICY.json').read_bytes())
    result = evaluate(json.loads(args.candidate.read_bytes()), args.action, args.evidence_root, policy)
    print(json.dumps(result))
    raise SystemExit(0 if result['allowed'] else 2)

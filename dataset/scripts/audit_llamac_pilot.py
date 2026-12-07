"""Audit the fixed three-participant release, keeping trials distinct from nights."""
import collections
import hashlib
import json
import zipfile
import numpy as np
from stage_two_tier_payloads import REPO, dump
from llamac_native_reader import read_llamac_respiration, read_llamac_questionnaire


def main():
    out = REPO / 'dataset/catalog/two_tier/round015'
    manifest = json.loads((out / 'LLAMAC_download_manifest.json').read_text('utf8'))
    rows = []; people = []
    for f in manifest['files']:
        p = REPO / f['cache_path']
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            names = sorted((n for n in z.namelist() if n.startswith('respiration_') and n.endswith('.csv')),
                           key=lambda x: int(x.rsplit('_', 1)[1][:-4]))
        answers = read_llamac_questionnaire(p)
        ids = [int(a['Trial']) for a in answers]
        people.append({'participant': p.stem, 'respiratory_trial_members': len(names), 'questionnaire_rows': len(answers),
                       'unique_questionnaire_trial_ids': len(set(ids)), 'questionnaire_fields': list(answers[0]) if answers else [],
                       'answers_are_emotional_self_report_not_apnea_annotations': True})
        # The initial fixed first/middle/last trials are read before expanding to all
        # already-downloaded respiratory members. No additional participant download.
        pilot = [names[i] for i in [0, len(names)//2, len(names)-1]]
        for n in pilot:
            r = read_llamac_respiration(p, n)
            assert r['values'].size == r['local_timestamps'].size
        for n in names:
            r = read_llamac_respiration(p, n); t = r['local_timestamps'].astype(np.int64); v = r['values']
            dt = np.diff(t); positive = dt[dt > 0]; med = float(np.median(positive)) if positive.size else None
            h = hashlib.sha256(t.astype('<i8').tobytes() + v.astype('<f8').tobytes()).hexdigest()
            trial = int(n.rsplit('_', 1)[1][:-4])
            rows.append({'record': p.stem + ':' + n, 'trial': trial, 'samples': int(v.size),
                         'first_local_timestamp': str(r['local_timestamps'][0]), 'last_local_timestamp': str(r['local_timestamps'][-1]),
                         'first_last_span_seconds': float((t[-1] - t[0]) / 1e6), 'finite_fraction': float(np.isfinite(v).mean()),
                         'min': float(v.min()), 'max': float(v.max()), 'zero_count': int((v == 0).sum()),
                         'nonincreasing_timestamp_steps': int((dt <= 0).sum()), 'median_positive_step_us': med,
                         'max_step_us': int(dt.max()) if dt.size else None,
                         'gaps_over_1_5_median_step': int((dt > 1.5 * med).sum()) if med else None,
                         'median_rate_hz_inferred_from_recorded_timestamps': 1e6 / med if med else None,
                         'matching_questionnaire_rows': ids.count(trial), 'time_and_values_sha256': h,
                         'values_only_sha256': hashlib.sha256(v.astype('<f8').tobytes()).hexdigest()})
    def duplicates(key):
        groups = collections.defaultdict(list)
        for r in rows: groups[r[key]].append(r['record'])
        return [g for g in groups.values() if len(g) > 1]
    report = {'status': 'THREE_PARTICIPANTS_NATIVE_RESPIRATION_AUDITED_PARTIAL_ONLY', 'participants': people,
              'participant_count': len(people), 'respiratory_trial_records_audited': len(rows), 'records': rows,
              'exact_time_and_value_duplicate_groups': duplicates('time_and_values_sha256'),
              'exact_values_only_duplicate_groups': duplicates('values_only_sha256'),
              'no_uniform_time_grid_or_cross_device_alignment_assumed': True,
              'other_modalities_in_original_archives_numerically_audited': False,
              'data_redistribution_license_status': 'OFFICIAL_CURRENT_AND_VERSION6_LICENSE_FIELDS_NULL_HOLD',
              'clinical_event_supervision_windows_added': 0, 'strict_training_nights_added': 0,
              'full_training_dedup_completed': False, 'new_TimeBase_evaluations': 0}
    dump(out / 'LLAMAC_native_audit.json', report)
    print(json.dumps({'participants': len(people), 'trials': len(rows),
                      'duration_range_seconds': [min(r['first_last_span_seconds'] for r in rows), max(r['first_last_span_seconds'] for r in rows)],
                      'samples_range': [min(r['samples'] for r in rows), max(r['samples'] for r in rows)],
                      'records_with_nonincreasing_clock': sum(r['nonincreasing_timestamp_steps'] > 0 for r in rows),
                      'records_with_gaps': sum(r['gaps_over_1_5_median_step'] > 0 for r in rows),
                      'time_value_duplicate_groups': len(duplicates('time_and_values_sha256'))}))


if __name__ == '__main__': main()

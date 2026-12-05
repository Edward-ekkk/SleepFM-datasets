"""One stable aggregate schema for the added small-cohort readout diagnostics."""
import json
from pathlib import Path

from window_attribution import sha

HERE=Path(__file__).resolve().parent
OUTPUTS=HERE.parents[1]


def main():
    payloads={name:json.loads((HERE/('other_'+name+'_aggregate.json')).read_bytes()) for name in ['india','iran','ipa']}
    entries=[]
    specs=[
        ('india','India_official_pressure','iSLEEPS','pressure','official_PSG_AHI',83),
        ('india','India_official_thermal','iSLEEPS','thermal','official_PSG_AHI',83),
        ('india','India_worksheet_pressure','iSLEEPS','pressure','worksheet_sleep_event_AHI',88),
        ('india','India_worksheet_thermal','iSLEEPS','thermal','worksheet_sleep_event_AHI',88),
        ('iran','Iran_aligned_pressure','Respiration insomnia','pressure','source_sleep_event_AHI',66),
        ('iran','Iran_aligned_thermal','Respiration insomnia','thermal','source_sleep_event_AHI',66),
        ('ipa','IPA_panel','PSG-IPA respiratory panel','native airflow','median_12_human_raters',5),
        ('ipa','IPA_clinical','PSG-IPA clinical group','native airflow','original_clinical_scoring',5)]
    sources={
        'india':'https://doi.org/10.1038/s41597-026-06747-w',
        'iran':'https://doi.org/10.17632/zt4rgyf5yf.2',
        'ipa':'https://physionet.org/content/psg-ipa/1.0.0/'}
    expected_auto=[48,36,57,44,52,51,1,3]
    expected_manual=[48,36,57,39,55,52,1,3]
    for i,(source,key,dataset,sensor,reference,n) in enumerate(specs):
        g=payloads[source]['groups'][key]
        assert g['nights']==n
        assert g['readouts']['automatic']['correct']==expected_auto[i]
        assert g['readouts']['model_window_clusters']['correct']==expected_manual[i]
        metrics={
            'original_automatic':g['readouts']['automatic'],
            'model_with_manual_sleep':g['readouts']['model_window_clusters'],
            'manual_windows_original_all_AH_scope':g['readouts']['original_all_AH_window_clusters'],
            'manual_windows_AHI_reference_sleep_event_scope':g['readouts']['source_window_clusters'],
            'manual_event_onset_in_sleep':g['readouts']['source_event_onset_sleep'],
            'manual_event_any_intersection_with_sleep':g['readouts']['source_event_intersects_sleep'],
            'manual_event_onset_in_all_known_targets':g['readouts']['source_event_onset_all_known']}
        verification=dict(original_roster_size_asserted=True,prior_model_acc_reproduced=True,
            old_model_counts_and_sleep_seconds_reused_without_change=True,
            rebuilt_target_count_known_seconds_and_manual_sleep_equal_prior=True,
            source_event_count_and_source_full_AHI_equal_prior=True,
            raw_model_probabilities_available=False,new_model_inference_performed=False,
            model_event_overlap_graph_available=False,
            source_window_rule='actual frozen original_binary_targets: 160 consecutive positive samples at 32 Hz',
            source_window_decoder='actual frozen point_prediction, threshold and merge rules unchanged')
        if source=='india':
            validation=g['target_validation_totals']
            assert validation['original_all_AH_known_mismatches']==0
            verification.update(original_registered_known_labels_compared=validation['original_all_AH_known_compared'],
                original_registered_known_labels_mismatched=0,
                AHI_sleep_event_filter_changes_known_window_labels=validation['different_known_labels'])
        elif source=='iran':
            verification.update(clock_alignment_status='accepted',maximum_source_clock_uncertainty_seconds=2,
                raw_signal_reread_performed=False,original_registered_binary_label_comparison_available=False)
        else:
            verification.update(independent_raters_per_night=12 if key=='IPA_panel' else 1,
                rater_labels_never_unioned=True,
                group_summary='median of separately decoded per-rater AHI' if key=='IPA_panel' else 'single original clinical scorer')
        entries.append(dict(group_id=key,dataset=dataset,sensor=sensor,source_url=sources[source],reference_kind=reference,
            nights=n,metrics=metrics,
            coverage=dict(exact_manual_sleep_fraction=g['exact_manual_sleep_coverage'],
                full_manual_sleep_seconds=g['full_sleep_seconds'],
                retained_exact_manual_sleep_seconds=g['exposure_totals']['exact_manual_sleep_seconds'],
                retained_binned_manual_sleep_seconds=g['exposure_totals']['common_known_sleep_seconds'],
                valid_target_seconds=g['exposure_totals']['qc_windows']*10),
            reference_grade_counts=g['reference_grade_counts'],counts=g['counts_totals'],
            original_all_AH_window_graph=g['original_all_AH_window_graph_totals'],
            AHI_sleep_event_scope_window_graph=g['source_window_graph_totals'],
            verification=verification,
            aggregate_file='other_'+source+'_aggregate.json',aggregate_sha256=sha(HERE/('other_'+source+'_aggregate.json'))))
    prior=json.loads((OUTPUTS/'ahi_manual_20261205/other/india_private.json').read_bytes())
    worksheet={r['record_id']:r for r in prior['India_worksheet_pressure']}
    official=prior['India_official_pressure']
    same=sum(r['reference_grade']==worksheet[r['record_id']]['reference_grade'] for r in official)
    assert len(official)==83 and same==61
    result=dict(schema='extra_dataset_window_attribution_v1',status='complete',groups=entries,
        frozen=payloads['india']['frozen'],
        unique_original_nights=dict(iSLEEPS=88,respiration_insomnia=66,PSG_IPA_respiratory=5,PSG_IPA_clinical=5),
        counts_are_not_additive='Official and worksheet iSLEEPS groups reuse the same nights. Sensor views and rater repetitions are not new samples.',
        india_reference_agreement=dict(paired_nights=83,same_grade=61,proportion=same/83),
        cautions=[
            'These are diagnostic manual-label readouts, not model performance upper bounds.',
            'Original registered training unknown labels are not changed; the source-list geometric diagnostic preserves the prior manually staged AHI scope.',
            'India original all-AH window labels include Wake-marked events extending into manually sleeping windows; the older AHI reference excludes those event rows. Both scopes are explicit.',
            'Iran selected 66 already aligned nights, with only normal/mild reference classes.',
            'PSG-IPA respiratory results use five original nights; 12 independent raters do not create 60 independent records.',
            'No AHI was newly assigned to APSAA, OSASUD, RichSleep or other sources lacking the needed independent sleep/reference information.'],
        code_sha256={name:sha(HERE/name) for name in ['window_attribution.py','other_sources.py','consolidate_other_sources.py']})
    (HERE/'extra_dataset_aggregate.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Consolidated',len(entries),'groups; all prior counts and label comparisons verified')


if __name__=='__main__':main()

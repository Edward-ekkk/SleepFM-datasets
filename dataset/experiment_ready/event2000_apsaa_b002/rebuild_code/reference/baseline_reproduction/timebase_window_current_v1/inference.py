"""Original-window TimeBase readout; no labels enter point prediction/features.

The cluster algorithm follows sah/ahi_predstage/metrics.py (anchors no farther
than 1.5 strides, within one uninterrupted predicted-sleep interval).  This is
an APPROXIMATE WINDOW-CLUSTER readout, not a precise respiratory-event detector.
The respiratory decision is >=, as in original TimeBase runtime.metrics.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np


CLASS_NAMES = ('normal', 'mild', 'moderate', 'severe')
READOUT_REVISION = 'original_10s_window_cluster_predicted_sleep_v1'
FEATURE_REVISION = 'window_evidence_only_v1'
FEATURE_NAMES = (
    'ahi', 'event_count', 'predicted_sleep_hours', 'observed_hours',
    'coverage_fraction', 'coverage_components', 'longest_gap_hours',
    'sleep_fraction', 'event_positive_fraction', 'event_entropy_mean',
    'sleep_entropy_mean', 'event_probability_margin_mean',
    'sleep_probability_margin_mean', 'subthreshold_event_score_mean',
    'near_threshold_negative_fraction', 'subthreshold_high_score_fraction',
    'event_count_threshold_cv', 'event_count_threshold_relative_range',
    'sleep_hours_threshold_cv', 'ahi_threshold_cv',
    'cluster_length_mean_seconds', 'cluster_length_max_seconds',
    'singleton_cluster_fraction', 'event_wake_fraction',
)


def severity(ahi: float) -> int:
    value = float(ahi)
    if not math.isfinite(value) or value < 0:
        raise ValueError('NONNEGATIVE_FINITE_AHI_REQUIRED')
    return int(np.searchsorted([5., 15., 30.], value, side='right'))


def _inputs(intervals, respiratory_probability, sleep_probability, recording_seconds):
    a = np.asarray(intervals, dtype=np.float64)
    if a.size == 0:
        a = np.empty((0, 2), dtype=np.float64)
    p = np.asarray(respiratory_probability, dtype=np.float64)
    s = np.asarray(sleep_probability, dtype=np.float64)
    duration = float(recording_seconds)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('POSITIVE_RECORDING_DURATION_REQUIRED')
    if a.ndim != 2 or a.shape[1] != 2 or p.shape != (len(a),) or s.shape != p.shape:
        raise ValueError('ALIGNED_WINDOW_ARRAYS_REQUIRED')
    if not all(np.isfinite(x).all() for x in (a, p, s)):
        raise ValueError('NONFINITE_PREDICTION_OR_TIME')
    if np.any((p < 0) | (p > 1)) or np.any((s < 0) | (s > 1)):
        raise ValueError('PROBABILITIES_MUST_BE_IN_UNIT_INTERVAL')
    if len(a):
        if np.any(a[:, 0] < 0) or np.any(a[:, 1] > duration + 1e-8):
            raise ValueError('PREDICTION_OUTSIDE_RECORDING')
        if not np.allclose(a[:, 1] - a[:, 0], 10., atol=1e-8, rtol=0):
            raise ValueError('ORIGINAL_TEN_SECOND_TARGETS_REQUIRED')
        if np.any(a[1:, 0] < a[:-1, 1] - 1e-8):
            raise ValueError('OVERLAPPING_DUPLICATE_OR_UNSORTED_WINDOWS')
    return a, p, s, duration


def _segments(intervals, selected):
    """Merge only touching selected intervals; gaps and Wake remain breaks."""
    segments = []
    for start, end in intervals[np.asarray(selected, bool)]:
        if segments and abs(start - segments[-1][1]) <= 1e-8:
            segments[-1][1] = float(end)
        else:
            segments.append([float(start), float(end)])
    return segments


def _clusters(intervals, positive, asleep):
    """Same anchor/segment rule as the original historical cluster function."""
    sleep_segments = _segments(intervals, asleep)
    anchors = intervals.mean(axis=1)
    groups, current, previous, previous_segment = [], [], None, None
    segment_index = 0
    for i, anchor in enumerate(anchors):
        while segment_index < len(sleep_segments) and anchor >= sleep_segments[segment_index][1]:
            segment_index += 1
        in_sleep = (segment_index < len(sleep_segments)
                    and sleep_segments[segment_index][0] <= anchor < sleep_segments[segment_index][1])
        if not positive[i] or not in_sleep:
            continue
        contiguous = (previous is not None and previous_segment == segment_index
                      and anchor - previous <= 15. + 1e-9)
        if not contiguous and current:
            groups.append(current)
            current = []
        current.append(i)
        previous, previous_segment = anchor, segment_index
    if current:
        groups.append(current)
    return [dict(start_seconds=float(intervals[g[0], 0]),
                 end_seconds=float(intervals[g[-1], 1]),
                 positive_windows=len(g),
                 boundary_resolution_seconds=10,
                 boundary_is_exact=False) for g in groups]


def point_prediction(intervals, respiratory_probability, sleep_probability,
                     recording_seconds, event_threshold, *, sleep_threshold=0.5,
                     include_clusters=False):
    """Return AHI/grade or an explicit failure; reference outcomes are absent.

    Both models predict the same original valid ten-second target intervals.
    The denominator and cluster gates therefore use identical observed time.
    No new 90% or four-hour exclusion rule is imposed on this original readout.
    """
    a, p, s, duration = _inputs(intervals, respiratory_probability, sleep_probability,
                               recording_seconds)
    threshold = float(event_threshold)
    if not math.isfinite(threshold) or not 0 <= threshold <= np.nextafter(1., np.inf):
        raise ValueError('INVALID_EVENT_THRESHOLD')
    if sleep_threshold != 0.5:
        raise ValueError('FIXED_SLEEP_THRESHOLD_05_REQUIRED')
    positive, asleep = p >= threshold, s >= 0.5
    clusters = _clusters(a, positive, asleep)
    observed = float(np.sum(a[:, 1] - a[:, 0]))
    tst = float(np.sum((a[:, 1] - a[:, 0])[asleep]))
    reasons = []
    if observed <= 0:
        reasons.append('no_valid_observation')
    if tst <= 0:
        reasons.append('zero_predicted_sleep')
    ahi = len(clusters) * 3600. / tst if not reasons else None
    result = dict(status='FAILED' if reasons else 'SUCCESS', failure_reasons=reasons,
                  predicted_ahi=ahi, original_grade=severity(ahi) if ahi is not None else None,
                  predicted_event_count=len(clusters), predicted_cluster_count=len(clusters),
                  predicted_sleep_seconds=tst, observed_seconds=observed,
                  recording_seconds=duration, coverage_fraction=observed/duration,
                  unobserved_seconds=max(0., duration-observed),
                  event_threshold=threshold, sleep_threshold=0.5,
                  comparison='ge', readout_revision=READOUT_REVISION,
                  event_count_kind='approximate_10s_window_clusters',
                  exact_event_boundaries=False, manual_sleep_used=False,
                  AHI_formula='predicted_window_clusters * 3600 / predicted_sleep_seconds',
                  observation_scope='common original valid 10s target intervals; no imputation',
                  review_required=bool(reasons))
    if include_clusters:
        result['clusters'] = clusters
    return result


def _entropy(probabilities):
    p = np.clip(probabilities, 1e-12, 1-1e-12)
    return -(p*np.log(p)+(1-p)*np.log1p(-p))/math.log(2.)


def patient_features(intervals, respiratory_probability, sleep_probability,
                     recording_seconds, event_threshold):
    """Observable proxies only; returns None when no valid point AHI exists.

    Subthreshold scores indicate possible missed-event risk, not actual missed
    event counts. Threshold perturbations are frozen probes, not fitted decoders.
    """
    a, p, s, duration = _inputs(intervals, respiratory_probability, sleep_probability,
                               recording_seconds)
    point = point_prediction(a, p, s, duration, event_threshold, include_clusters=True)
    if point['status'] != 'SUCCESS':
        return None
    sleep = s >= .5
    positive = p >= event_threshold
    negative_sleep = sleep & ~positive
    coverage = _segments(a, np.ones(len(a), bool))
    bounds = np.r_[0., np.asarray(coverage).reshape(-1), duration]
    gaps = bounds[1::2] - bounds[0::2]
    lengths = np.asarray([c['end_seconds']-c['start_seconds'] for c in point['clusters']])
    counts, tst_probes, ahi_probes = [], [], []
    for delta in (-.1, -.05, 0., .05, .1):
        threshold = np.clip(event_threshold+delta, 0., np.nextafter(1., np.inf))
        counts.append(len(_clusters(a, p >= threshold, sleep)))
        probe_sleep = s >= .5+delta
        probe_tst = float(np.sum((a[:, 1]-a[:, 0])[probe_sleep])) / 3600.
        tst_probes.append(probe_tst)
        if probe_tst > 0:
            ahi_probes.append(len(_clusters(a, positive, probe_sleep))/probe_tst)
    cv = lambda x: float(np.std(x) / max(float(np.mean(x)), 1e-8)) if len(x) else 0.
    values = dict(
        ahi=point['predicted_ahi'], event_count=float(point['predicted_cluster_count']),
        predicted_sleep_hours=point['predicted_sleep_seconds']/3600.,
        observed_hours=point['observed_seconds']/3600., coverage_fraction=point['coverage_fraction'],
        coverage_components=float(len(coverage)), longest_gap_hours=float(np.max(gaps))/3600.,
        sleep_fraction=float(np.mean(sleep)), event_positive_fraction=float(np.mean(positive)),
        event_entropy_mean=float(np.mean(_entropy(p))), sleep_entropy_mean=float(np.mean(_entropy(s))),
        event_probability_margin_mean=float(np.mean(np.abs(p-event_threshold))),
        sleep_probability_margin_mean=float(np.mean(np.abs(s-.5))),
        subthreshold_event_score_mean=float(np.mean(p[negative_sleep])) if negative_sleep.any() else 0.,
        near_threshold_negative_fraction=float(np.sum(negative_sleep & (p >= event_threshold-.1)) / max(int(sleep.sum()), 1)),
        subthreshold_high_score_fraction=float(np.sum(negative_sleep & (p >= .5)) / max(int(sleep.sum()), 1)),
        event_count_threshold_cv=cv(counts),
        event_count_threshold_relative_range=float(np.ptp(counts)/max(float(np.mean(counts)), 1.)),
        sleep_hours_threshold_cv=cv(tst_probes), ahi_threshold_cv=cv(ahi_probes),
        cluster_length_mean_seconds=float(np.mean(lengths)) if len(lengths) else 0.,
        cluster_length_max_seconds=float(np.max(lengths)) if len(lengths) else 0.,
        singleton_cluster_fraction=float(np.mean([c['positive_windows']==1 for c in point['clusters']])) if lengths.size else 0.,
        event_wake_fraction=float(np.sum(positive & ~sleep)/max(int(positive.sum()), 1)))
    if set(values) != set(FEATURE_NAMES) or not np.isfinite(list(values.values())).all():
        raise ValueError('FEATURE_CONTRACT_VIOLATION')
    return values


def binary_metrics(labels, probabilities, threshold=.5):
    y, p = np.asarray(labels), np.asarray(probabilities, float)
    if y.ndim != 1 or p.shape != y.shape or not len(y) or not np.isin(y, [0,1]).all():
        raise ValueError('NONEMPTY_BINARY_LABELS_REQUIRED')
    if not np.isfinite(p).all() or np.any((p<0)|(p>1)):
        raise ValueError('FINITE_PROBABILITIES_REQUIRED')
    pred = p >= threshold
    cm = np.bincount(2*y.astype(int)+pred.astype(int), minlength=4).reshape(2,2)
    den = cm.sum(0)+cm.sum(1)
    f1 = np.divide(2*cm.diagonal(), den, out=np.zeros(2), where=den>0)
    return dict(accuracy=float(np.trace(cm)/len(y)), macro_f1=float(np.mean(f1)),
                threshold=float(threshold), confusion=cm.tolist(), windows=len(y))


def select_threshold(labels, probabilities):
    """Exact original TimeBase tied-score sweep, including no-positive endpoint."""
    raw, p = np.asarray(labels), np.asarray(probabilities, dtype=np.float64)
    binary_metrics(raw, p)  # Validate before integer conversion or empty reductions.
    y = raw.astype(np.int64)
    order = np.argsort(-p, kind='stable')
    scores, truth = p[order], y[order]
    end = np.r_[np.flatnonzero(scores[:-1] != scores[1:]), len(scores)-1]
    tp = np.cumsum(truth)[end].astype(float)
    fp = end+1-tp
    fn, tn = y.sum()-tp, len(y)-y.sum()-fp
    f1 = np.divide(2*tp, 2*tp+fp+fn, out=np.zeros_like(tp), where=2*tp+fp+fn>0)
    f0 = np.divide(2*tn, 2*tn+fp+fn, out=np.zeros_like(tn), where=2*tn+fp+fn>0)
    values = (f1+f0)/2
    best = np.flatnonzero(np.isclose(values, values.max(), rtol=0, atol=1e-12))
    chosen = best[np.argmin(np.abs(scores[end[best]]-.5))]
    threshold = float(scores[end[chosen]])
    selected = binary_metrics(y,p,threshold)
    endpoint = binary_metrics(y,p,float(np.nextafter(p.max(),np.inf)))
    if endpoint['macro_f1'] > selected['macro_f1']:
        return endpoint['threshold'], endpoint
    return threshold, selected


def evaluate_points(points: Iterable[dict], references: dict, *, reference_kind='official_ahi_a0h3a'):
    """Count failed point predictions as diagnostic errors; MAE needs valid AHI.

    ``references`` maps record_id to a numeric AHI. The caller must invoke this
    separately for official and adjusted-XML coverage references, never pool them.
    """
    if reference_kind not in ('official_ahi_a0h3a','adjusted_xml_common_coverage'):
        raise ValueError('EXPLICIT_REFERENCE_KIND_REQUIRED')
    rows=list(points)
    ids=[r['record_id'] for r in rows]
    if len(ids)!=len(set(ids)):
        raise ValueError('DUPLICATE_RECORD_PREDICTION')
    cm=np.zeros((4,5),int); errors=[]; unknown=[]; failed=[]
    for row in rows:
        ref=references.get(row['record_id'])
        if ref is None or not math.isfinite(float(ref)) or float(ref)<0:
            unknown.append(row['record_id']);continue
        truth=severity(ref)
        pred=row.get('predicted_ahi')
        if row.get('status')!='SUCCESS' or pred is None or not math.isfinite(float(pred)) or pred<0:
            cm[truth,4]+=1;failed.append(row['record_id']);continue
        cm[truth,severity(pred)]+=1;errors.append(float(pred)-float(ref))
    den=cm.sum(1)+cm[:,:4].sum(0)
    f1=np.divide(2*np.diag(cm[:,:4]),den,out=np.zeros(4),where=den>0)
    n=int(cm.sum())
    return dict(reference_kind=reference_kind, nights=len(rows), eligible_reference_nights=n,
                successful_nights=len(errors), failed_nights=len(failed), unknown_reference_nights=len(unknown),
                accuracy=float(np.trace(cm[:,:4])/n) if n else None,
                macro_f1=float(f1.mean()) if n else None, confusion_with_reject_column=cm.tolist(),
                ahi_mae=float(np.mean(np.abs(errors))) if errors else None,
                ahi_bias=float(np.mean(errors)) if errors else None, ahi_n=len(errors),
                metric_scope='fixed prediction population; failures count as diagnostic errors; continuous metrics require valid pairs',
                failure_record_ids=failed, unknown_reference_record_ids=unknown)

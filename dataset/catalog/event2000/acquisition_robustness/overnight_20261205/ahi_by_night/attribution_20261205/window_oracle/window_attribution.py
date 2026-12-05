"""Attribute AHI disagreement to observation, 10-second readout, and model scores.

This module uses the ORIGINAL frozen label and decoder functions.  A source
event raster is binary only. Unknown annotation windows remain -1 in a separate
array and are excluded identically from all matched-scope readouts. Manual-label
readouts are diagnostic counterfactuals, not performance bounds.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

THRESHOLD = 0.519871711730957
DECODER_SHA = 'f3da2d4802f8ef1cbd9fa3c2266a4fe16eeda384155929407586288593984f09'
DEFAULT_RELEASE = Path('/mnt/data1/workspaces/yimiao/sleep/sah/timebase/runs/timebase_window_current_20261115/versions/7ccce9bf08a499c2')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_frozen_release(release=DEFAULT_RELEASE):
    release = Path(release)
    source = json.loads((release/'SOURCE_RELEASE.json').read_bytes())
    modules = {}
    for name in ('inference', 'data'):
        rel = 'timebase_window_current_v1/' + name + '.py'
        path = release/'code'/rel
        digest = sha(path)
        assert digest == source['files'][rel], (name, digest)
        if name == 'inference':
            assert digest == DECODER_SHA
        spec = importlib.util.spec_from_file_location('_original_'+name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        modules[name] = mod
    return (modules['inference'].point_prediction,
            modules['data'].original_binary_targets,
            dict(release=str(release), decoder_sha256=DECODER_SHA,
                 label_code_sha256=sha(release/'code/timebase_window_current_v1/data.py'),
                 source_release_sha256=sha(release/'SOURCE_RELEASE.json'), threshold=THRESHOLD))


def grade(value):
    return None if value is None else int(np.searchsorted([5., 15., 30.], value, side='right'))


def source_targets(onsets, ends, duration, starts, target_fn):
    """Union A/H intervals at 32 Hz, then invoke the pinned training target code.

    A sample at i/32 is positive exactly when onset <= i/32 < end. The original
    target code requires 160 CONSECUTIVE positive samples within a 320-sample
    central target. It accepts labels after the frozen 900-second edge trim.
    """
    duration = int(duration)
    assert duration > 1800
    starts = np.asarray(starts, np.int64)
    onsets, ends = np.asarray(onsets, float), np.asarray(ends, float)
    assert onsets.shape == ends.shape and onsets.ndim == 1
    assert np.isfinite(onsets).all() and np.isfinite(ends).all()
    assert ((onsets >= 0) & (ends > onsets)).all()
    raster = np.zeros(duration*32, np.uint8)
    for onset, end in zip(onsets, ends):
        lo = max(0, min(len(raster), math.ceil(float(onset)*32)))
        hi = max(0, min(len(raster), math.ceil(float(end)*32)))
        raster[lo:hi] = 1
    return target_fn(raster[900*32:-900*32], starts)


def _contains(intervals, points):
    intervals, points = np.asarray(intervals, float).reshape(-1, 2), np.asarray(points, float)
    answer = np.zeros(len(points), bool)
    if len(intervals):
        idx = np.searchsorted(intervals[:, 0], points, side='right')-1
        ok = idx >= 0
        answer[ok] = points[ok] < intervals[idx[ok], 1]
    return answer


def _visible(intervals, onsets, ends):
    """Count an original event once if ANY positive-duration overlap exists."""
    intervals = np.asarray(intervals, float).reshape(-1, 2)
    visible = np.zeros(len(onsets), bool)
    if len(intervals):
        idx = np.searchsorted(intervals[:, 1], onsets, side='right')
        ok = idx < len(intervals)
        visible[ok] = intervals[idx[ok], 0] < ends[ok]
    return visible


def _segments(intervals):
    out = []
    for start, end in np.asarray(intervals).reshape(-1, 2):
        if out and abs(start-out[-1][1]) < 1e-8:
            out[-1][1] = float(end)
        else:
            out.append([float(start), float(end)])
    return np.asarray(out, float).reshape(-1, 2)


def overlap_graph(onsets, ends, selected, clusters):
    """Bipartite overlap audit without forcing one-to-one event matching."""
    selected = np.asarray(selected, float).reshape(-1, 2)
    clusters = np.asarray(clusters, float).reshape(-1, 2)
    visible = _visible(selected, onsets, ends)
    on, end = onsets[visible], ends[visible]
    nr, npred = len(on), len(clusters)
    parent = np.arange(nr+npred)

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return int(i)

    edges = 0
    if npred:
        left = np.searchsorted(clusters[:, 1], on, side='right')
        right = np.searchsorted(clusters[:, 0], end, side='left')
        for i, (lo, hi) in enumerate(zip(left, right)):
            for j in range(lo, hi):
                assert min(end[i], clusters[j, 1]) > max(on[i], clusters[j, 0])
                parent[root(nr+j)] = root(i)
                edges += 1
    components = {}
    for i in range(nr+npred):
        counts = components.setdefault(root(i), [0, 0])
        counts[int(i >= nr)] += 1
    out = Counter()
    for r, p in components.values():
        if r == 0: out['prediction_no_overlap'] += p
        elif p == 0: out['annotation_no_overlap'] += r
        elif r == p == 1: out['one_to_one'] += 1
        elif r == 1:
            out['split_extra'] += p-1
            out['split_components'] += 1
        elif p == 1:
            out['merged_missing'] += r-1
            out['merge_components'] += 1
        else:
            out['complex_net'] += p-r
            out['complex_components'] += 1
    assert (out['prediction_no_overlap']-out['annotation_no_overlap']
            + out['split_extra']-out['merged_missing']+out['complex_net']) == npred-nr
    segments = _segments(selected)
    n_segments = np.zeros(nr, np.int64)
    if len(segments):
        n_segments = (np.searchsorted(segments[:, 0], end, side='left')
                      - np.searchsorted(segments[:, 1], on, side='right'))
    out.update(visible_source_events=nr, clusters=npred, links=edges,
               events_crossing_selected_components=int((n_segments > 1).sum()),
               source_events_intersecting_extra_components=int(np.maximum(n_segments-1, 0).sum()))
    return dict(out)


def _read(decode, intervals, probs, asleep, duration):
    result = decode(intervals, probs, asleep.astype(float), duration, THRESHOLD,
                    include_clusters=True)
    clusters = np.array([[c['start_seconds'], c['end_seconds']] for c in result.pop('clusters')], float).reshape(-1, 2)
    return result, clusters


def analyze_arrays(starts, resp_prob, sleep_prob, manual_sleep_seconds,
                   known_sleep_seconds, onsets, ends, duration,
                   full_sleep_seconds, event_targets, *, decode, target_fn,
                   reference_ahi=None):
    """Return one private night/view row; all matched comparisons share exposure."""
    starts = np.asarray(starts, np.int64)
    rp, sp = np.asarray(resp_prob, float), np.asarray(sleep_prob, float)
    ms, ks = np.asarray(manual_sleep_seconds, float), np.asarray(known_sleep_seconds, float)
    on, end = np.asarray(onsets, float), np.asarray(ends, float)
    labels = np.asarray(event_targets, np.int8)
    assert starts.ndim == 1 and all(x.shape == starts.shape for x in (rp, sp, ms, ks, labels))
    assert np.all(np.diff(starts) > 0) and np.isin(labels, [-1, 0, 1]).all()
    assert np.isfinite(ms).all() and ((0 <= ms) & (ms <= ks+1e-6) & (ks <= 10+1e-6)).all()
    assert len(on) == len(end) and (np.diff(on) >= 0).all()
    assert full_sleep_seconds > 0
    truth = source_targets(on, end, duration, starts, target_fn)
    mismatch = (labels >= 0) & (labels != truth)
    if mismatch.any():
        raise ValueError('SOURCE_EVENT_TO_REGISTERED_TARGET_MISMATCH:'+str(int(mismatch.sum())))
    centers = np.column_stack((starts+40, starts+50)).astype(float)
    stage_known = ks >= 10-1e-6
    event_known = labels >= 0
    same = stage_known & event_known
    asleep = ms >= 5-1e-6
    intervals = centers[same]
    selected = intervals[asleep[same]]
    automatic, _ = _read(decode, centers, rp, sp >= .5, duration)
    manual_prior, _ = _read(decode, centers[stage_known], rp[stage_known], asleep[stage_known], duration)
    model, model_clusters = _read(decode, intervals, rp[same], asleep[same], duration)
    manual, manual_clusters = _read(decode, intervals, truth[same].astype(float), asleep[same], duration)
    assert model['predicted_sleep_seconds'] == manual['predicted_sleep_seconds']
    denominator = model['predicted_sleep_seconds']
    ref_ahi = len(on)*3600/float(full_sleep_seconds) if reference_ahi is None else float(reference_ahi)
    direct_counts = dict(onset_sleep=int(_contains(selected, on).sum()),
                         intersects_sleep=int(_visible(selected, on, end).sum()),
                         onset_all_known=int(_contains(intervals, on).sum()),
                         midpoint_sleep=int(_contains(selected, (on+end)/2).sum()))
    values = dict(automatic=automatic['predicted_ahi'], manual_sleep_previous=manual_prior['predicted_ahi'],
                  model_window_clusters=model['predicted_ahi'],
                  source_window_clusters=manual['predicted_ahi'])
    for key, n in direct_counts.items():
        values['source_event_'+key] = n*3600/denominator if denominator else None
    count_map = dict(model_window_clusters=model['predicted_event_count'],
                     source_window_clusters=manual['predicted_event_count'], **direct_counts)
    visible = _visible(selected, on, end)
    onset_seen = _contains(selected, on)
    result = dict(reference_ahi=ref_ahi, reference_grade=grade(ref_ahi), full_events=len(on),
                  full_sleep_seconds=float(full_sleep_seconds), duration_seconds=int(duration),
                  ahi=values, grade={k: grade(v) for k, v in values.items()}, counts=count_map,
                  automatic_replay=dict(count=automatic['predicted_event_count'], sleep_seconds=automatic['predicted_sleep_seconds']),
                  original_manual_replay=dict(count=manual_prior['predicted_event_count'], sleep_seconds=manual_prior['predicted_sleep_seconds']),
                  exposure=dict(qc_windows=len(starts), stage_known_windows=int(stage_known.sum()),
                                event_known_windows=int(event_known.sum()), common_known_windows=int(same.sum()),
                                event_unknown_among_stage_known=int((stage_known & ~event_known).sum()),
                                common_known_sleep_windows=int((same & asleep).sum()),
                                common_known_sleep_seconds=denominator,
                                exact_manual_sleep_seconds=float(ms[same].sum()),
                                common_known_center_seconds=int(same.sum())*10,
                                source_positive_windows=int((truth[same] == 1).sum()),
                                source_positive_sleep_windows=int((truth[same & asleep] == 1).sum()),
                                source_unknown_windows=int((~event_known).sum()),
                                source_positive_geometric_among_unknown=int((truth[~event_known] == 1).sum())),
                  boundaries=dict(visible_event_onset_outside=int((visible & ~onset_seen).sum()),
                                  onset_vs_intersection_count_delta=direct_counts['intersects_sleep']-direct_counts['onset_sleep']),
                  source_window_graph=overlap_graph(on, end, selected, manual_clusters),
                  model_window_graph=overlap_graph(on, end, selected, model_clusters),
                  target_validation=dict(compared_known=int(event_known.sum()), mismatch=0))
    result['count_differences'] = dict(
        source_window_minus_source_onset=manual['predicted_event_count']-direct_counts['onset_sleep'],
        source_window_minus_source_intersection=manual['predicted_event_count']-direct_counts['intersects_sleep'],
        model_window_minus_source_window=model['predicted_event_count']-manual['predicted_event_count'],
        model_window_minus_source_intersection=model['predicted_event_count']-direct_counts['intersects_sleep'])
    return result


def summarize(rows):
    rows = list(rows)
    result = dict(nights=len(rows))
    if not rows:
        return result
    result['reference_grade_counts'] = [sum(r['reference_grade'] == k for r in rows) for k in range(4)]
    result['readouts'] = {}
    for key in rows[0]['ahi']:
        cm = np.zeros((4, 4), int)
        errors = []
        for r in rows:
            val = r['ahi'][key]
            if val is None: continue
            cm[r['reference_grade'], grade(val)] += 1
            errors.append(val-r['reference_ahi'])
        errors = np.asarray(errors, float)
        result['readouts'][key] = dict(
            valid=int(cm.sum()), correct=int(cm.trace()), accuracy_fixed_roster=float(cm.trace()/len(rows)),
            accuracy_valid=float(cm.trace()/cm.sum()) if cm.sum() else None,
            confusion_reference_by_prediction=cm.tolist(),
            mean_absolute_error=float(np.abs(errors).mean()) if len(errors) else None,
            mean_signed_error=float(errors.mean()) if len(errors) else None,
            median_signed_error=float(np.median(errors)) if len(errors) else None)
    for name in ('counts', 'count_differences', 'exposure', 'boundaries', 'source_window_graph', 'model_window_graph', 'target_validation'):
        total = Counter()
        for r in rows: total.update(r[name])
        result[name+'_totals'] = dict(total)
    result['full_events'] = sum(r['full_events'] for r in rows)
    result['full_sleep_seconds'] = sum(r['full_sleep_seconds'] for r in rows)
    result['exact_manual_sleep_coverage'] = result['exposure_totals']['exact_manual_sleep_seconds']/result['full_sleep_seconds']
    for direct in ('source_event_onset_sleep', 'source_event_intersects_sleep'):
        a, b = 'source_window_clusters', 'model_window_clusters'
        paired = [r for r in rows if all(r['ahi'][k] is not None for k in (direct, a, b))]
        result['paired_against_'+direct] = dict(
            nights=len(paired),
            source_window_grade_differs=sum(r['grade'][a] != r['grade'][direct] for r in paired),
            model_window_grade_differs=sum(r['grade'][b] != r['grade'][direct] for r in paired),
            source_window_mean_abs_ahi_difference=float(np.mean([abs(r['ahi'][a]-r['ahi'][direct]) for r in paired])) if paired else None,
            model_window_mean_abs_ahi_difference=float(np.mean([abs(r['ahi'][b]-r['ahi'][direct]) for r in paired])) if paired else None)
    return result

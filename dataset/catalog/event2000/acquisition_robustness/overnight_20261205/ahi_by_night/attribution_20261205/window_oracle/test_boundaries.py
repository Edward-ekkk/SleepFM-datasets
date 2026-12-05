"""Synthetic checks for exact training targets, unknowns, and event boundaries."""
import argparse
from pathlib import Path
import json
import numpy as np

from window_attribution import DEFAULT_RELEASE, THRESHOLD, analyze_arrays, load_frozen_release, overlap_graph, source_targets


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--release', type=Path, default=DEFAULT_RELEASE)
    a = p.parse_args()
    decode, targets, identity = load_frozen_release(a.release)
    passed = []
    starts = np.array([900, 910, 920, 930], np.int64)
    duration = 2400

    def lab(spans):
        on, end = np.array(spans, float).reshape(-1, 2).T
        return source_targets(on, end, duration, starts, targets)

    assert lab([(940, 944), (946, 950)])[0] == 0
    passed.append('eight_total_but_no_five_contiguous_seconds_is_negative')
    assert lab([(940, 945)])[0] == 1
    assert lab([(940, 945-1/32)])[0] == 0
    assert lab([(940+1/32, 945+1/32)])[0] == 1
    passed.append('exact_160_samples_inclusive_boundary')
    assert lab([(940, 943), (943, 945)])[0] == 1
    assert lab([(940, 943), (943+1/32, 945+1/32)])[0] == 0
    passed.append('touching_interval_union_and_one_sample_gap')
    # Two source events with a short recovery can produce consecutive positive
    # targets and therefore one cluster, even with exact manual labels.
    spans = np.array([[940, 955], [958, 973]], float)
    y = lab(spans)
    assert y.tolist() == [1, 1, 1, 0]
    intervals = np.column_stack((starts+40, starts+50))
    out = decode(intervals, y.astype(float), np.ones(4), duration, THRESHOLD, include_clusters=True)
    assert out['predicted_event_count'] == 1
    graph = overlap_graph(spans[:, 0], spans[:, 1], intervals, np.array([[940, 970]]))
    assert graph['merged_missing'] == 1
    passed.append('two_manual_events_can_merge_under_original_window_readout')
    # A source event crossing an excluded center remains one source event,
    # while the original cluster rule returns two separate clusters.
    s = np.array([900, 920], np.int64)
    windows = np.column_stack((s+40, s+50))
    out = decode(windows, np.ones(2), np.ones(2), duration, THRESHOLD, include_clusters=True)
    graph = overlap_graph(np.array([938.]), np.array([975.]), windows, windows)
    assert out['predicted_event_count'] == 2 and graph['split_extra'] == 1
    passed.append('excluded_gap_splits_one_source_event')
    # Known negative is retained; unknown positive is removed, never zeroed.
    y_unknown = y.copy(); y_unknown[1] = -1
    row = analyze_arrays(starts, y.astype(float), np.ones(4), np.full(4, 10.), np.full(4, 10.),
                         spans[:, 0], spans[:, 1], duration, 1000., y_unknown,
                         decode=decode, target_fn=targets)
    assert row['exposure']['source_unknown_windows'] == 1
    assert row['exposure']['common_known_windows'] == 3
    assert row['exposure']['source_positive_geometric_among_unknown'] == 1
    assert row['counts']['source_window_clusters'] == 2
    passed.append('unknown_positive_excluded_identically_from_model_and_manual')
    # Event touches an interval boundary but has no positive overlap.
    graph = overlap_graph(np.array([930., 940.]), np.array([940., 950.]),
                          np.array([[940., 950.]]), np.array([[940., 950.]]))
    assert graph['visible_source_events'] == 1 and graph['one_to_one'] == 1
    passed.append('half_open_boundary_touch_not_event_overlap')
    print(json.dumps(dict(status='passed', checks=passed, frozen=identity), indent=2))


if __name__ == '__main__': main()

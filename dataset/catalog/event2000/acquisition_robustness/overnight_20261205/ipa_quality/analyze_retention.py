"""Attribute existing PSG-IPA quality exclusions to observed native EDF properties and original annotations."""
from collections import Counter
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import pyedflib
from scipy.optimize import linear_sum_assignment

CHANNELS = ("Flow", "SpO2", "Thor", "Abdo")
RESP = (0, 2, 3)
BINS = ("no_native_endpoint", "single_sample", "two_or_more_under_0.25s", "0.25_to_under_1s",
        "1_to_under_5s", "5s_or_longer")
TYPES = ("apnea", "central apnea", "mixed apnea", "obstructive apnea", "hypopnea", "central hypopnea", "obstructive hypopnea")
FAMILY = ("all_apnea_only", "all_hypopnea_only", "mixed_or_union")
SUBTYPES = TYPES + ("mixed_or_union",)


def check(condition, why):
    if not condition:
        raise ValueError(why)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def count_codes(values, labels):
    return dict(zip(labels, np.bincount(values.astype(int), minlength=len(labels)).tolist()))


def interval_support(intervals, starts):
    merged = []
    for l, r in sorted(intervals):
        if not merged or l > merged[-1][1]:
            merged.append([l, r])
        else:
            merged[-1][1] = max(r, merged[-1][1])
    hit = np.zeros(len(starts), bool)
    centers = (starts + 40)*32
    for l, r in merged:
        if r-l >= 160:
            hit |= np.minimum(centers+320, r) - np.maximum(centers, l) >= 160
    return hit


def labels_for(row, raw, starts, adapter):
    n = int(row["recording_seconds"])*32
    votes = np.zeros(len(starts), dtype=np.int32)
    raters, common, stagecode = [], np.ones(len(starts), bool), None
    for ref in row["ratings"]:
        rid = row["record_id"]
        file = raw / "Resp_events/Annotations/manual" / (rid + "_manual_scorer" + str(ref["scorer"]) + ".edf")
        check(sha(file) == ref["manual_edf_sha256"], "manual reference identity")
        annotations, _, _ = adapter.decimal_tals(file)
        published = adapter.reference_plan(annotations, starts, n)[0]["respiratory_target"]
        known = published >= 0
        common &= known
        bytype = {name: [] for name in TYPES}
        for v in annotations:
            if v["label"].lower() in adapter.POSITIVE:
                bytype[v["label"].lower()].append((v["start_sample32"], v["end_sample32"]))
        union = interval_support([i for items in bytype.values() for i in items], starts)
        check(np.array_equal(union[known], published[known]), "direct interval intersections vs registered union")
        votes += (published == 1)
        support = np.zeros(len(starts), dtype=np.uint8)
        for i, name in enumerate(TYPES):
            support |= interval_support(bytype[name], starts).astype(np.uint8) << i
        raters.append(support)
        if stagecode is None:
            raster = np.zeros(n, dtype=np.uint8)
            stages = {"Sleep stage N1": 1, "Sleep stage N2": 2, "Sleep stage N3": 3, "Sleep stage R": 4}
            for v in annotations:
                if v["label"] in stages:
                    raster[v["start_sample32"]:v["end_sample32"]] = stages[v["label"]]
            c = (starts+40)*32
            by_sample = raster[c[:, None] + np.arange(320)]
            stagecode = np.where(np.all(by_sample == by_sample[:, :1], axis=1), by_sample[:, 0], 5)
    votes[~common] = -1
    check(np.all(stagecode[common] > 0), "all known centers assigned sleep stage or transition")
    support = np.stack(raters)
    family = np.full(len(starts), 2, dtype=np.uint8)
    family[np.all((support != 0) & ((support & 112) == 0), axis=0)] = 0
    family[np.all((support != 0) & ((support & 15) == 0), axis=0)] = 1
    subtype = np.full(len(starts), len(TYPES), dtype=np.uint8)
    for i in range(len(TYPES)):
        subtype[np.all(support == (1 << i), axis=0)] = i
    return votes, stagecode, family, subtype, support


def any_in(mask, a, b):
    offsets = np.r_[0, np.cumsum(mask, dtype=np.int32)]
    return offsets[b] != offsets[a]


def waveform(row, raw, starts):
    rid = row["record_id"]
    source = raw / "Resp_events/PSG" / (rid + ".edf")
    check(sha(source) == row["source_signal_sha256"], "native signal identity")
    shape = (4, len(starts))
    native, strict = np.zeros(shape, bool), np.zeros(shape, bool)
    polarity, bins = np.zeros(shape, np.uint8), np.zeros(shape, np.uint8)
    maxsamples = np.zeros(shape, np.int32)
    flow_location = np.zeros(len(starts), dtype=np.uint8)
    with pyedflib.EdfReader(str(source)) as edf:
        for j, ch in enumerate(row["channels"]):
            fs = ch["native_fs_hz"]
            check(ch["canonical_channel"] == CHANNELS[j], "source channel order")
            idx = edf.getSignalLabels().index(ch["source_channel"])
            x = edf.readSignal(idx, digital=True)
            check(hashlib.sha256(np.asarray(x, dtype="<i4").tobytes()).hexdigest() == ch["native_digital_int32_sha256"],
                  "raw channel hash")
            a, b = starts*fs, (starts+80)*fs
            if j == 1:
                physical = edf.readSignal(idx)
                bad = ~np.isfinite(physical) | (physical <= 0) | (physical > 100)
                native[j] = strict[j] = any_in(bad, a, b)
                continue
            check(np.isfinite(edf.readSignal(idx)).all(), "unexpected nonfinite respiratory samples")
            low, high = (x == edf.getDigitalMinimum(idx)), (x == edf.getDigitalMaximum(idx))
            signed = high.astype(np.int8) - low.astype(np.int8)
            native[j] = any_in(signed != 0, a, b)
            halo = 10*(fs//32) if fs > 32 else 0
            strict[j] = any_in(signed != 0, a-halo, b+halo)
            polarity[j] = any_in(low, a, b).astype(np.uint8) + 2*any_in(high, a, b).astype(np.uint8)
            if j == 0:
                in_center = any_in(signed != 0, (starts+40)*fs, (starts+50)*fs)
                flow_location = np.select([in_center, native[j], strict[j]], [3, 2, 1], 0).astype(np.uint8)
            boundaries = np.r_[0, np.flatnonzero(signed[1:] != signed[:-1])+1, len(x)]
            active = signed[boundaries[:-1]] != 0
            left, right = boundaries[:-1][active], boundaries[1:][active]
            lengths = right-left
            first, last = np.searchsorted(right, a, side="right"), np.searchsorted(left, b, side="left")
            for w in np.flatnonzero(first < last):
                maxsamples[j, w] = np.max(lengths[first[w]:last[w]])
            L = maxsamples[j]
            check(np.array_equal(L > 0, native[j]), "native run location")
            bins[j] = np.select([L == 0, L == 1, L/fs < .25, L/fs < 1, L/fs < 5],
                                [0, 1, 2, 3, 4], 5)
    strictcode = np.sum(strict * (1 << np.arange(4))[:, None], axis=0)
    nativecode = np.sum(native * (1 << np.arange(4))[:, None], axis=0)
    return strictcode, nativecode, bins, maxsamples, polarity, flow_location


def matched_indices(starts, votes, stage):
    cases, controls = [], []
    for s in np.unique(stage[votes == 12]):
        p = np.flatnonzero((votes == 12) & (stage == s))
        n = np.flatnonzero((votes == 0) & (stage == s))
        if not len(n):
            continue
        d = np.abs(starts[p, None] - starts[n])
        unmatched = (len(p)+1)*1801
        cost = np.concatenate([np.where((d >= 80) & (d <= 1800), d, 2*unmatched),
                               np.full((len(p), len(p)), unmatched, dtype=np.int64)], axis=1)
        pp, nn = linear_sum_assignment(cost)
        use = nn < len(n)
        cases.extend(p[pp[use]])
        controls.extend(n[nn[use]])
    cases, controls = np.asarray(cases, dtype=np.int64), np.asarray(controls, dtype=np.int64)
    check(len(controls) == len(np.unique(controls)) and np.array_equal(stage[cases], stage[controls]), "matched stage/IDs")
    return cases, controls


def summarize(index, strict, native, bins, polarity, location):
    idx = np.asarray(index)
    a, b = strict[idx], native[idx]
    rank = bins[:, idx].max(axis=0)
    reason = np.select([a == 0, b == 0, rank == 0], [0, 1, 2], rank.astype(int)+2)
    check(np.all((b & ~a) == 0) and np.all((b[b != 0] & ~2 != 0) == (rank[b != 0] != 0)), "source invalid masks")
    return {"centers": len(idx), "valid": int(np.count_nonzero(a == 0)),
            "strict_invalid_mask_by_bits": np.bincount(a, minlength=16).tolist(),
            "native_invalid_mask_by_bits": np.bincount(b, minlength=16).tolist(),
            "disjoint_context_reason": count_codes(reason, ("retained", "FIR_halo_alone", "SpO2_alone") + BINS[1:]),
            "native_run_bin_by_channel": {CHANNELS[j]: count_codes(bins[j, idx], BINS) for j in RESP},
            "native_polarity_by_channel": {CHANNELS[j]: count_codes(polarity[j, idx], ("neither","lower_only","upper_only","both")) for j in RESP},
            "nasal_native_location": count_codes(location[idx], ("clear","only_extended_FIR_halo","only_context_outside_center","in_10s_center"))}


def combine(parts):
    first = parts[0]
    if isinstance(first, dict):
        return {k: combine([p[k] for p in parts]) for k in first}
    if isinstance(first, list):
        return np.asarray(parts).sum(axis=0).tolist()
    return sum(parts)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "dataset-root", "parent-audit", "parent-protocol", "parent-results", "protocol", "output"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--private-features", type=Path)
    a = p.parse_args()
    proto, original, audit = [json.loads(f.read_bytes()) for f in [a.protocol, a.parent_protocol, a.parent_audit]]
    check(sha(a.parent_protocol) == proto["parent_protocol_sha256"] and sha(a.parent_results) == proto["parent_results_sha256"],
          "parent study")
    parent = json.loads(a.parent_results.read_bytes())
    audit_wire = a.parent_audit.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    check(hashlib.sha256(audit_wire).hexdigest() == parent["source_audit_sha256"], "original audit")
    adapter_path = a.dataset_root / "experiment_ready/additional_v1/build_sources.py"
    check(sha(adapter_path) == original["adapter_sha256"] and sha(a.dataset_root/"experiment_ready/common.py") == original["common_sha256"],
          "source interpretation")
    spec = importlib.util.spec_from_file_location("ipa_adapter", adapter_path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    check(set(TYPES) == adapter.POSITIVE, "complete seven subtype vocabulary")
    results = []
    for row in audit["records"]:
        starts = np.arange(900, row["recording_seconds"]-900-80+1, 10, dtype=np.int64)
        votes, stage, family, subtype, support = labels_for(row, a.raw, starts, adapter)
        strict, native, bins, maxsamples, polarity, loc = waveform(row, a.raw, starts)
        known = votes >= 0
        counts = np.zeros((16,13), dtype=np.int64)
        np.add.at(counts, (strict[known], votes[known]), 1)
        check(counts.tolist() == row["geometric_common_sleep_known_counts_by_invalid_channel_bitmask_and_positive_votes_0_to_12"],
              "independent raw quality by manual votes vs primary audit")
        cases, ctrls = matched_indices(starts, votes, stage)
        distance = np.abs(starts[cases]-starts[ctrls])
        check(np.all((distance >= 80) & (distance <= 1800)), "matched time constraints")
        pos = np.flatnonzero(votes == 12)
        groups = {"unanimous_positive": pos, "unanimous_negative": np.flatnonzero(votes == 0),
                  "disputed": np.flatnonzero((votes>0) & (votes<12)), "matched_positive": cases, "matched_negative": ctrls}
        qs = {k: summarize(v, strict, native, bins, polarity, loc) for k,v in groups.items()}
        sub = {}
        for group, names, values in [("unanimous_fine_type", SUBTYPES, subtype), ("unanimous_family", FAMILY, family)]:
            sub[group] = {name: {"before": int(np.sum(values[pos] == i)),
                                 "retained": int(np.sum((values[pos] == i) & (strict[pos] == 0)))} for i,name in enumerate(names)}
        sub["per_rater_individual_subtype_supports_multiple_allowed"] = {
            v: {"before": int(np.sum((support[:, pos] & (1<<i)) > 0)),
                "retained": int(np.sum((support[:, pos[strict[pos] == 0]] & (1<<i)) > 0))}
            for i,v in enumerate(TYPES)}
        sub["per_rater_cross_type_union_without_one_qualifying_type"] = {
            "before": int(np.sum(support[:,pos] == 0)), "retained": int(np.sum(support[:,pos[strict[pos] == 0]] == 0))}
        paircode = (strict[cases] == 0).astype(int)*2 + (strict[ctrls] == 0).astype(int)
        match = count_codes(paircode, ("neither_retained","negative_only_retained","positive_only_retained","both_retained"))
        balance = {str(i): {"case_candidates": int(np.sum(stage[pos] == i)), "matched": int(np.sum(stage[cases] == i))}
                   for i in range(1,6)}
        results.append({"record_id": row["record_id"], "groups": qs, "subtypes_on_unanimous_positive": sub,
                        "matched_pair_retention": match, "matched_by_stage_1_2_3_REM_transition": balance,
                        "matched_pair_separation_seconds": [int(distance.min()),float(np.median(distance)),int(distance.max())] if len(distance) else None})
        if a.private_features:
            a.private_features.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(a.private_features/(row["record_id"]+".npz"), starts=starts, votes=votes, stage=stage,
                                strict=strict, native=native, maxsamples=maxsamples, polarity=polarity, loc=loc,
                                family=family, subtype=subtype, cases=cases, ctrls=ctrls)
        print(row["record_id"], len(pos), len(cases), match, flush=True)
    aggregate = {k: combine([r[k] for r in results]) for k in ("groups","subtypes_on_unanimous_positive","matched_pair_retention",
                                                               "matched_by_stage_1_2_3_REM_transition")}
    out = {"protocol_sha256": sha(a.protocol), "parent_results_sha256": sha(a.parent_results), "records": results,
           "all_nights": aggregate}
    a.output.write_bytes((json.dumps(out, indent=2, allow_nan=False)+"\n").encode())


if __name__ == "__main__":
    main()

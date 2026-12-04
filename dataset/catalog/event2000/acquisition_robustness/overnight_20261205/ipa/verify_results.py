"""Check public receipts and cross-rater arithmetic; optionally re-check all 330 label pairs against private labels."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np

from evaluate_manual import bindings, original_audit_sha, ranges, require, sha


def div(a, b):
    return a/b if b else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ["audit", "results", "protocol", "gate"]:
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--private-labels", type=Path)
    a = p.parse_args()
    audit, run, protocol, gate = [json.loads(path.read_bytes()) for path in (a.audit, a.results, a.protocol, a.gate)]
    require(original_audit_sha(a.audit) == run["source_audit_sha256"]
            and sha(a.protocol) == run["protocol_sha256"] == audit["protocol_sha256"]
            and sha(a.gate) == run["training_gate_sha256"], "receipt digests")
    screen = bindings(protocol, audit, gate)
    require(run["status"] == "COMPLETE" and len(audit["records"]) == len(run["records"]) == 5, "all five nights")
    overall_votes = np.zeros(13, np.int64)
    overall_calls = np.zeros(13, np.int64)
    full_votes = np.zeros(13, np.int64)
    for source, result in zip(audit["records"], run["records"]):
        key = result["record_key"]
        require(key == source["record_key"], "night alignment")
        if not screen[key]["release_for_frozen_inference"]:
            require(result["status"] == "training_overlap_hold", "held night scored")
            continue
        ratings = result["rater_comparisons"]
        require([r["scorer"] for r in ratings] == list(range(1, 13)), "all scorers")
        votes = np.asarray(result["vote_counts_0_to_12"])
        calls = np.asarray(result["model_positive_count_by_vote_0_to_12"])
        m = np.asarray(source["geometric_common_sleep_known_counts_by_invalid_channel_bitmask_and_positive_votes_0_to_12"])
        require(np.array_equal(m[0], votes) and m.shape == (16, 13) and np.all((0 <= calls) & (calls <= votes))
                and m.sum() == source["geometric_common_sleep_known"] and votes.sum() == source["strict_common_sleep_known"]
                and sum(source["geometric_center_counts_by_invalid_channel_bitmask_0_to_15"]) == source["geometric_centers"],
                "quality and annotation denominators")
        require(sum(r["tp"] for r in ratings) == np.dot(np.arange(13), calls) and
                sum(r["positive_windows"] for r in ratings) == np.dot(np.arange(13), votes), "independent vote identities")
        for ref, r in zip(source["ratings"], ratings):
            tn, fp, fn, tp = (r[k] for k in ("tn", "fp", "fn", "tp"))
            require(ref["signal_valid_sleep_known_positive"] == tp+fn and r["windows"] == tp+fp+fn+tn == votes.sum()
                    and tp+fp == calls.sum() and r["positive_f1"] == div(2*tp, 2*tp+fp+fn)
                    and r["sensitivity"] == div(tp, tp+fn) and r["precision"] == div(tp, tp+fp),
                    "fixed prediction or metric consistency")
            ap = r["average_precision"]
            require(ap is None if tp+fn == 0 else 0 <= ap <= 1, "AP support")
        if a.private_labels is not None:
            private = a.private_labels / (source["record_id"] + ".labels.npz")
            require(sha(private) == source["private_label_package_sha256"], "manual label bytes")
            with np.load(private, allow_pickle=False) as z:
                labels, starts = z["manual_targets"], z["starts"]
            known = (labels >= 0).all(axis=0)
            digest = hashlib.sha256(starts[known].astype("<i8").tobytes()).hexdigest()
            require(digest == result["common_center_starts_seconds_int64le_sha256"], "same scoring centers")
            y = labels[:, known]
            f1, agreement = [], []
            for left, right in itertools.combinations(y, 2):
                f1.append(div(2*int(np.count_nonzero((left == 1) & (right == 1))), int(left.sum()+right.sum())))
                agreement.append(float(np.mean(left == right)))
            require(ranges(f1) == result["pairwise_rater_positive_f1"] and
                    ranges(agreement) == result["pairwise_rater_fraction_agreeing"], "pairwise independent re-count")
        overall_votes += votes
        overall_calls += calls
        full_votes += m.sum(axis=0)
    require(overall_votes.tolist() == run["unique_centers_by_vote_0_to_12"] and
            overall_calls.tolist() == run["model_positive_centers_by_vote_0_to_12"], "cross-night exposure")
    print(json.dumps({"status": "VERIFIED", "night_count": len(run["records"]),
                      "common_centers": int(overall_votes.sum()), "unanimous_positive_before_quality": int(full_votes[-1]),
                      "retained_unanimous_positive": int(overall_votes[-1]), "positive_calls_unanimous_positive": int(overall_calls[-1]),
                      "retained_disputed": int(overall_votes[1:-1].sum()), "positive_calls_disputed": int(overall_calls[1:-1].sum()),
                      "retained_unanimous_negative": int(overall_votes[0]), "positive_calls_unanimous_negative": int(overall_calls[0])}))


if __name__ == "__main__":
    main()

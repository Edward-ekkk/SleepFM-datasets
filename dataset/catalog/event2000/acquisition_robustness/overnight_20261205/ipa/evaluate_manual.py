"""Score each overlap-released night once; compare the fixed vector to twelve independent manual ratings."""
import argparse
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path

import numpy as np


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def original_audit_sha(path):
    # The audit passed to the archived GPU run used CRLF. A text checkout can normalize it to LF.
    wire = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return hashlib.sha256(wire).hexdigest()


def ranges(items):
    values = [v for v in items if v is not None]
    return {"defined": len(values), "undefined": len(items) - len(values), "min": min(values) if values else None,
            "median": float(np.median(values)) if values else None, "max": max(values) if values else None}


def cm(y, classified):
    return np.bincount(2*y + classified, minlength=4)


def bindings(protocol, audit, gate):
    require(gate["status"] == "COMPLETE" and gate["error_references"] == 0, "training waveform gate incomplete")
    require(gate["inputs"]["manifest_sha256"] == protocol["training_manifest_sha256"], "training cohort")
    require(gate["scope"]["fitted_nights"] == 6173 and gate["scope"]["fitted_people"] == 4316, "training scope")
    keys = {r["record_key"] for r in audit["records"]}
    screen = {r["record_key"]: r for r in gate["records"]}
    require(len(gate["records"]) == len(screen) == len(keys) and screen.keys() == keys, "gate roster")
    for row in audit["records"]:
        release = screen[row["record_key"]]
        require(release["source_signal_sha256"] == row["source_signal_sha256"]
                and release["signal_sha256"] == row["normalized_signal_sha256"]
                and release["plan_sha256"] == row["plan_sha256"]
                and release["additional_visits_of_training_people_screened"] == 122
                and release["fitted_nights_screened"] == 6173
                and isinstance(release["release_for_frozen_inference"], bool), "gate has wrong source/scope")
        if release["release_for_frozen_inference"]:
            require(release["fitted_and_extra_unresolved_waveform_alerts"] == 0
                    and release["normalized_payload_exactly_reproduced"] and release["release_native_all_four_channels_rehashed"],
                    "release lacks waveform or model input evidence")
    return screen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["protocol", "audit", "gate", "model-root", "frozen-reader", "inputs", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    a = parser.parse_args()
    protocol, audit, gate = [json.loads(p.read_bytes()) for p in [a.protocol, a.audit, a.gate]]
    require(audit["status"] == "COMPLETE" and audit["protocol_sha256"] == sha(a.protocol), "preflight binding")
    require([r["record_id"] for r in audit["records"]] == protocol["eligible_nights"], "complete source roster")
    require(sha(a.frozen_reader) == protocol["runtime_sha256"], "frozen runtime")
    spec = importlib.util.spec_from_file_location("ipa_frozen", a.frozen_reader)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    require(runtime.THRESHOLD == protocol["cutoff"] and runtime.CHECKPOINT == protocol["checkpoint_sha256"],
            "decoder and checkpoint changed")
    screen = bindings(protocol, audit, gate)
    results = []
    predict = None
    vote_all = np.zeros(13, dtype=np.int64)
    positive_all = np.zeros_like(vote_all)
    for row in audit["records"]:
        rid, key = row["record_id"], row["record_key"]
        if not screen[key]["release_for_frozen_inference"]:
            results.append({"record_key": key, "status": "training_overlap_hold"})
            continue
        label_path, signal_path = a.inputs / (rid + ".labels.npz"), a.inputs / (rid + ".npz")
        require(sha(label_path) == row["private_label_package_sha256"] and
                sha(signal_path) == row["normalized_signal_sha256"], "inference bytes")
        with np.load(label_path, allow_pickle=False) as labels, np.load(signal_path, allow_pickle=False) as data:
            starts, ratings = labels["starts"], labels["manual_targets"]
            x = data["x"]
        require(starts.shape == (row["signal_valid_centers"],) and ratings.shape == (12, len(starts))
                and np.isin(ratings, [-1, 0, 1]).all(), "manual series")
        require(x.dtype == np.float32 and x.shape == (4, row["recording_seconds"] * 32), "four channel shape")
        if predict is None:
            predict = runtime.init_frozen(a.model_root)
        parts = []
        for begin in range(0, len(starts), 64):
            batch = np.stack([x[:, s*32:(s+80)*32] for s in starts[begin:begin+64]])
            require(np.isfinite(batch).all(), "invalid context")
            parts.append(predict(batch))
        probs = np.concatenate(parts)
        require(probs.dtype == np.float32 and probs.shape == starts.shape and np.isfinite(probs).all()
                and np.all((0 <= probs) & (probs <= 1)), "probability vector")
        known = np.all(ratings >= 0, axis=0)
        require(int(known.sum()) == row["strict_common_sleep_known"], "common center denominator")
        y, common_scores = ratings[:, known], probs[known]
        classified = (common_scores >= protocol["cutoff"]).astype(np.int64)
        votes = np.sum(y, axis=0)
        hist = np.bincount(votes, minlength=13)
        hits = np.bincount(votes[classified == 1], minlength=13)
        require(hist.tolist() == row["label_vote_histogram_0_to_12_on_common_centers"], "common votes")
        vote_all += hist
        positive_all += hits
        comparisons = []
        for index, expert in enumerate(protocol["manual_scorer_ids"]):
            target = y[index]
            score = runtime.metric(cm(target, classified))
            score.update(scorer=expert, average_precision=runtime.average_precision(target, common_scores),
                         positive_prevalence=float(target.mean()) if len(target) else None)
            comparisons.append(score)
        pairwise = []
        for i, j in itertools.combinations(range(12), 2):
            pair = runtime.metric(cm(y[i], y[j]))
            pairwise.append((pair["positive_f1"], float(np.mean(y[i] == y[j])) if len(votes) else None))
        metrics = ["positive_f1", "sensitivity", "average_precision", "precision", "positive_windows", "positive_prevalence"]
        probability_digest = hashlib.sha256(probs.astype("<f4", copy=False).tobytes()).hexdigest()
        center_digest = hashlib.sha256(starts[known].astype("<i8", copy=False).tobytes()).hexdigest()
        results.append({
            "record_key": key, "status": "scored", "geometric_centers": row["geometric_centers"],
            "strict_centers_predicted_once": len(probs), "common_sleep_known_scored_centers": int(known.sum()),
            "common_sleep_known_center_hours": float(known.sum()) / 360,
            "common_center_starts_seconds_int64le_sha256": center_digest,
            "all_strict_probabilities_float32le_sha256": probability_digest,
            "frozen_positive_calls_on_common_centers": int(classified.sum()),
            "rater_comparisons": comparisons, "rater_ranges": {k: ranges([v[k] for v in comparisons]) for k in metrics},
            "zero_positive_raters": sum(v["positive_windows"] == 0 for v in comparisons),
            "vote_counts_0_to_12": hist.tolist(), "model_positive_count_by_vote_0_to_12": hits.tolist(),
            "unanimous_negative": int(hist[0]), "split_votes": int(hist[1:12].sum()), "unanimous_positive": int(hist[12]),
            "pairwise_rater_positive_f1": ranges([x[0] for x in pairwise]),
            "pairwise_rater_fraction_agreeing": ranges([x[1] for x in pairwise])})
        print(rid, len(probs), int(known.sum()), "completed", flush=True)
    out = {"status": "COMPLETE", "protocol_sha256": sha(a.protocol), "source_audit_sha256": original_audit_sha(a.audit),
           "training_gate_sha256": sha(a.gate), "frozen_runtime_sha256": sha(a.frozen_reader),
           "checkpoint_sha256": protocol["checkpoint_sha256"], "cutoff": protocol["cutoff"], "records": results,
           "total_unique_scored_centers": int(vote_all.sum()), "unique_centers_by_vote_0_to_12": vote_all.tolist(),
           "model_positive_centers_by_vote_0_to_12": positive_all.tolist()}
    a.output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

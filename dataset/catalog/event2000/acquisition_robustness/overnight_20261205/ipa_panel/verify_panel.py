"""Independently check published panels against vote histograms and optional individual labels."""
import argparse
import json
from pathlib import Path

import numpy as np


def check_metrics(target, decision, score, reported):
    from sklearn.metrics import average_precision_score, confusion_matrix, f1_score
    cm = confusion_matrix(target, decision, labels=[False,True]).ravel().tolist()
    assert cm == [reported[k] for k in ("tn","fp","fn","tp")]
    if target.any() or decision.any():
        assert np.isclose(f1_score(target, decision), reported["positive_f1"])
    else:
        assert reported["positive_f1"] is None
    if score is not None:
        if target.any():
            assert np.isclose(average_precision_score(target, score), reported["average_precision"], atol=1e-12, rtol=0)
        else:
            assert reported["average_precision"] is None


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--scores", type=Path)
    args = parser.parse_args()
    if bool(args.labels) != bool(args.scores):
        parser.error("Provide --labels and --scores together.")
    read = lambda p: json.loads(p.read_bytes())
    analysis = read(here / "results.json")
    original = read(here.parent / "ipa/results.json")
    audit = read(here.parent / "ipa/source_audit.json")
    votes, hits, before, labels, probs = [], [], [], [], []
    results = [*analysis["records"], analysis["pooled"]]
    for r in original["records"]:
        votes.append(r["vote_counts_0_to_12"])
        hits.append(r["model_positive_count_by_vote_0_to_12"])
    for r in audit["records"]:
        before.append(np.asarray(r["geometric_common_sleep_known_counts_by_invalid_channel_bitmask_and_positive_votes_0_to_12"]).sum(axis=0))
    if args.scores:
        with np.load(args.scores, allow_pickle=False) as raw:
            for row in audit["records"]:
                rid = row["record_id"]
                with np.load(args.labels / (rid + ".labels.npz"), allow_pickle=False) as lab:
                    ratings = lab["manual_targets"].T
                mask = (ratings >= 0).all(axis=1)
                labels.append(ratings[mask].astype(bool))
                probs.append(raw[rid][mask])
        labels.append(np.concatenate(labels))
        probs.append(np.concatenate(probs))
    for items in (votes,hits,before):
        items.append(np.sum(items,axis=0))
    for i, item in enumerate(results):
        for key in ("strict_majority","ties_positive","ties_excluded"):
            with_label = [k for k in range(13) if key != "ties_excluded" or k != 6]
            positive = [k for k in with_label if k >= (6 if key == "ties_positive" else 7)]
            m = item["full_panel"][key]
            assert [sum(hist[i][k] for k in positive) for hist in (before,votes,hits)] == [m[k] for k in ("all_known_positive","positive_windows","tp")]
            assert sum(before[i][k] for k in with_label) == m["all_known_sleep"]
            assert sum(votes[i][k] for k in with_label) == m["windows"]
            if args.scores:
                sums = labels[i].sum(axis=1)
                valid = np.isin(sums, with_label)
                s = probs[i][valid]
                check_metrics(np.isin(sums[valid],positive), s >= analysis["threshold"], s, m)
        if args.scores:
            for j, row in enumerate(item["held_out"]):
                assert row["reader"] == j+1
                # Drop the scored rater's column before constructing the panel.
                others = np.delete(labels[i], j, axis=1)
                ref = np.median(others, axis=1).astype(bool)
                check_metrics(ref, labels[i][:,j], None, row["held_out_reader"])
                check_metrics(ref, probs[i] >= analysis["threshold"], probs[i], row["model"])
    print("Six sets of full-panel denominators verified." +
          (" All 72 held-out comparisons and model APs reproduced independently." if args.scores else ""))


if __name__ == "__main__":
    main()

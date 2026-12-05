"""Compare a held-out technician and the frozen model to the other eleven technicians."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def ratio(a, b):
    return a / b if b else None


def metrics(y, called, scores=None):
    tn, fp, fn, tp = map(int, np.bincount(2 * y.astype(int) + called.astype(int), minlength=4))
    out = dict(tn=tn, fp=fp, fn=fn, tp=tp, windows=len(y), positive_windows=tp+fn,
               recall=ratio(tp, tp+fn), precision=ratio(tp, tp+fp), positive_f1=ratio(2*tp, 2*tp+fp+fn))
    if scores is not None:
        ap = None
        if tp+fn:
            order = np.argsort(-scores, kind="stable")
            end = np.r_[np.flatnonzero(np.diff(scores[order]) != 0), len(scores)-1]
            true_at_end = np.cumsum(y[order])[end]
            ap = float(np.dot(np.diff(np.r_[0,true_at_end]), true_at_end/(end+1)) / (tp+fn))
        out["average_precision"] = ap
    return out


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def panel(labels, scores, all_votes, threshold):
    votes = labels.sum(axis=0)
    scored_hist = np.bincount(votes, minlength=13)
    detected_hist = np.bincount(votes[scores >= threshold], minlength=13)
    assert (scored_hist <= all_votes).all()
    result = {}
    for name, minimum, omit_ties in (("strict_majority",7,False), ("ties_positive",6,False), ("ties_excluded",7,True)):
        use = votes != 6 if omit_ties else np.ones(len(votes), dtype=bool)
        all_pos = int(all_votes[minimum:].sum())
        m = metrics(votes[use] >= minimum, scores[use] >= threshold, scores[use])
        assert m["positive_windows"] == scored_hist[minimum:].sum() and m["tp"] == detected_hist[minimum:].sum()
        m.update(all_known_sleep=int(all_votes.sum()) - (int(all_votes[6]) if omit_ties else 0),
                 all_known_positive=all_pos, positive_missing_input=all_pos-m["positive_windows"],
                 positive_coverage=ratio(m["positive_windows"],all_pos), detected_over_all_positive=ratio(m["tp"],all_pos))
        result[name] = m
    return result


def held_out(labels, scores, threshold, ids):
    votes = labels.sum(axis=0)
    rows = []
    for i, reader in enumerate(ids):
        ref = (votes - labels[i]) >= 6
        model = metrics(ref, scores >= threshold, scores)
        human = metrics(ref, labels[i])
        diff = None if model["positive_f1"] is None or human["positive_f1"] is None else model["positive_f1"] - human["positive_f1"]
        rows.append(dict(reader=reader, model=model, held_out_reader=human, paired_f1_difference=diff))
    return rows


def run(args):
    here = Path(__file__).resolve().parent
    protocol = json.loads((here / "protocol.json").read_bytes())
    src = here.parent / "ipa"
    paths = [src / "results.json", src / "source_audit.json", here.parent / "recheck/full_reconciliation.json"]
    for path, field in zip(paths, ("source_result_sha256_lf", "source_audit_sha256_lf", "full_training_reconciliation_sha256_lf")):
        assert digest(path.read_bytes().replace(b"\r\n", b"\n")) == protocol[field]
    old, audit = (json.loads(p.read_bytes()) for p in paths[:2])
    ids = json.loads((src / "protocol.json").read_bytes())["manual_scorer_ids"]
    assert ids == list(range(1, 13))
    previous = {r["record_key"]:r for r in old["records"]}
    threshold = old["cutoff"]
    ratings, vectors, histograms, records = [], [], [], []
    with np.load(args.scores, allow_pickle=False) as vector:
        assert set(vector.files) == {r["record_id"] for r in audit["records"]} and len(vector.files) == 5
        for source in audit["records"]:
            rid = source["record_id"]
            original = previous[source["record_key"]]
            file = args.labels / (rid + ".labels.npz")
            assert digest(file.read_bytes()) == source["private_label_package_sha256"]
            with np.load(file, allow_pickle=False) as z:
                starts, full_labels = z["starts"], z["manual_targets"]
            known = np.all(full_labels >= 0, axis=0)
            assert np.array_equal(full_labels >= 0, np.broadcast_to(known, full_labels.shape))
            assert digest(starts[known].astype("<i8").tobytes()) == original["common_center_starts_seconds_int64le_sha256"]
            assert vector[rid].dtype == np.float32 and vector[rid].shape == starts.shape
            assert digest(vector[rid].astype("<f4", copy=False).tobytes()) == original["all_strict_probabilities_float32le_sha256"]
            y, s = full_labels[:,known].astype(np.int64), vector[rid][known]
            assert y.shape == (12,len(s)) and np.isin(y,[0,1]).all() and np.isfinite(s).all()
            counts = np.asarray(source["geometric_common_sleep_known_counts_by_invalid_channel_bitmask_and_positive_votes_0_to_12"])
            votes = y.sum(axis=0)
            assert np.array_equal(counts[0], np.bincount(votes,minlength=13))
            assert np.bincount(votes[s >= threshold], minlength=13).tolist() == original["model_positive_count_by_vote_0_to_12"]
            for i, comp in enumerate(original["rater_comparisons"]):
                m = metrics(y[i],s >= threshold,s)
                assert ids[i] == comp["scorer"] and all(m[k] == comp[k] for k in ("tp","tn","fn","fp"))
                assert (m["average_precision"] is None and comp["average_precision"] is None) or np.isclose(m["average_precision"],comp["average_precision"])
            all_votes = counts.sum(axis=0)
            records.append(dict(record_id=rid, full_panel=panel(y,s,all_votes,threshold), held_out=held_out(y,s,threshold,ids)))
            ratings.append(y)
            vectors.append(s)
            histograms.append(all_votes)
    y, s = np.concatenate(ratings, axis=1), np.concatenate(vectors)
    assert len(s) == old["total_unique_scored_centers"]
    pooled = {"full_panel":panel(y,s,np.sum(histograms,axis=0),threshold), "held_out":held_out(y,s,threshold,ids)}
    for i, row in enumerate(pooled["held_out"]):
        for side in ("model", "held_out_reader"):
            for k in ("tp","fp","tn","fn"):
                assert row[side][k] == sum(r["held_out"][i][side][k] for r in records)
    data = dict(protocol_sha256=digest((here/"protocol.json").read_bytes().replace(b"\r\n", b"\n")),
                frozen_checkpoint_sha256=old["checkpoint_sha256"], threshold=threshold, records=records, pooled=pooled)
    args.output.write_bytes((json.dumps(data, indent=2, allow_nan=False)+"\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("scores","labels","output"):
        parser.add_argument("--"+option,type=Path,required=True)
    run(parser.parse_args())

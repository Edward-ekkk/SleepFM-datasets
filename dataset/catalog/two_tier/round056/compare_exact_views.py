"""Compare stored four-channel arrays at two fixed extents using a private reference receipt.

Usage: python compare_exact_views.py PRIVATE_PLAN DATASET_DIR OUTPUT_DIR
The public legacy NPZs needed for length ties are downloaded anonymously.
The result is an exact representation check. It cannot establish participant identity.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

import numpy as np


CHANNELS = ["Flow", "SpO2", "Thor", "Abdo"]
PLAN_SHA = "9286d59e6fb5d6574d61913a7f1931cb144b3a3953baccf5ef481e7d74e04853"
PUBLIC_REV = "71bee01e31b59573b885a6c459631e311fa6c9aa"
EDGE = 900 * 32


def checked_bytes(data, expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError("Source content differs from its frozen receipt")
    return data


def json_lines(data):
    return [json.loads(line) for line in data.splitlines() if line.strip()]


def four_digests(values):
    if set(values) != set(CHANNELS):
        raise ValueError("Unexpected channel names")
    return tuple(values[channel] for channel in CHANNELS)


def legacy_digests(query, registry_row):
    from_url = registry_row["signal_npz_path"]
    base = "https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/"
    with urlopen(base + PUBLIC_REV + "/dataset/" + quote(from_url), timeout=60) as stream:
        payload = checked_bytes(stream.read(), query["current_source_signal_sha256"])
    with np.load(BytesIO(payload), allow_pickle=False) as data:
        x = data["x"].astype("<f4")
        valid = data["signal_valid_1s"]
    if list(x.shape) != query["expected_shape"]:
        raise ValueError("Unexpected legacy dimensions")
    x[1] *= 100
    comparison = BytesIO()
    np.savez_compressed(comparison, x=x, signal_valid_1s=valid)
    checked_bytes(comparison.getvalue(), query["sha256"])
    return [tuple(sha256(row.tobytes()).hexdigest() for row in view)
            for view in (x, x[:, EDGE:-EDGE])]


def compare(plan_path, dataset_dir):
    plan = json.loads(checked_bytes(plan_path.read_bytes(), PLAN_SHA))
    return compare_plan(plan, dataset_dir, {"mesa": 1874, "mros1": 2738, "mros2": 930}, PLAN_SHA)


def compare_plan(plan, dataset_dir, expected_counts, input_sha):
    frozen = (dataset_dir/"experiment_ready/training_ready_v2/registry.jsonl").read_bytes()
    registry = {r["record_key"]: r for r in json_lines(checked_bytes(frozen, plan["registry_sha256"]))}
    assert len(plan["targets"]) == len(registry) == 1108
    assert {q["record_key"] for q in plan["targets"]} == set(registry)
    reference_counts = Counter(b["cohort"] for b in plan["baselines"])
    assert reference_counts == expected_counts
    assert len({b["record_key"] for b in plan["baselines"]}) == sum(expected_counts.values())
    by_length = defaultdict(Counter)
    for b in plan["baselines"]:
        assert b["fs"] == 32 and b["dtype"] == "float32" and b["trim_seconds"] == 900
        assert b["expected_shape"][0] == 4 and b["channel_keys"] == [c+"/signal_samples" for c in CHANNELS]
        by_length[b["expected_shape"][1]][four_digests(b["previous_channel_sha256"])] += 1
    tables = {}
    report = []
    for q in plan["targets"]:
        r = registry[q["record_key"]]
        assert q["current_admitted_record"] == r and q["current_source_signal_sha256"] == r["source_signal_sha256"]
        assert q["fs"] == 32 and q["clock_offset_seconds"] == 0 and q["channel_order"] == CHANNELS
        assert q["expected_shape"][0] == 4 and q["expected_shape"][1] > 2*EDGE
        path = r["source_registry"]
        table_key = path, r["source_registry_sha256"]
        if table_key not in tables:
            body = checked_bytes((dataset_dir/path).read_bytes(), r["source_registry_sha256"])
            tables[table_key] = {(i["dataset_id"], i["record_id"]): i for i in json_lines(body)}
        src = tables[table_key][r["dataset_id"], r["record_id"]]
        assert src.get("normalized_shape", src.get("signal_shape")) == q["expected_shape"]
        assert src.get("signal_sha256",src.get("signal_npz_sha256")) == r["source_signal_sha256"]
        n = q["expected_shape"][1]
        buckets = [by_length.get(n, {}), by_length.get(n-2*EDGE, {})]
        method = "unequal_lengths_only"
        hits = [0, 0]
        if any(buckets):
            if src.get("native_cache_sha256") == q["sha256"]:
                geometry = src["input_geometry"]
                assert geometry["trim_each_end_seconds"] == 900 and geometry["channels"] == CHANNELS and geometry["sampling_hz"] == 32
                hashes = [four_digests(src[k]) for k in ("source_channel_sha256", "trimmed_channel_sha256")]
                method = "bound_source_channel_hashes"
            else:
                hashes = legacy_digests(q, src)
                method = "public_npz_reproduced_to_private_comparison_sha256"
            hits = [bucket.get(digests, 0) for bucket, digests in zip(buckets, hashes)]
        report.append(dict(record_key=r["record_key"], dataset_id=r["dataset_id"], method=method,
                           full_same_length_pairs=sum(buckets[0].values()), cropped_same_length_pairs=sum(buckets[1].values()),
                           full_exact_pairs=hits[0], cropped_exact_pairs=hits[1]))
    fields = ["full_same_length_pairs","cropped_same_length_pairs","full_exact_pairs","cropped_exact_pairs"]
    def totals(rows):
        return dict(candidates=len(rows),methods=dict(Counter(r["method"] for r in rows)),
                    **{f:sum(r[f] for r in rows) for f in fields})
    return report, dict(scope="Two extents of the stored target at 32 Hz compared with the as-stored reference. Historical reference hashes; no fresh HDF reread or shifted/scale-invariant matching.",
                        plan_sha256=input_sha,registry_sha256=plan["registry_sha256"],references=dict(reference_counts),
                        distinct_reference_digest_tuples=sum(map(len,by_length.values())),
                        candidate_reference_pairs_per_extent=len(report)*sum(reference_counts.values()),
                        overall=totals(report),by_dataset={d:totals([r for r in report if r["dataset_id"]==d])
                                                          for d in sorted({r["dataset_id"] for r in report})})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private_plan","dataset_dir","output_dir"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    rows, summary = compare(args.private_plan,args.dataset_dir)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/"exact_views.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8",newline="\n")
    (args.output_dir/"exact_views_by_record.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf8",newline="\n")
    print(summary["overall"])

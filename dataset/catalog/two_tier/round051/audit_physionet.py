"""Join public PhysioNet source checksums and age eligibility to the frozen candidate registry."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Checksum mismatch in {path.name}")
    return data


def unique(rows, key):
    result = {}
    for row in rows:
        identifier = row[key]
        if identifier in result:
            raise ValueError(f"Repeated {key} in input")
        result[identifier] = row
    return result


def audit(dataset, age_file, sums_file, coverage_file):
    manifest_data = checked(sums_file, MANIFEST_SHA)
    sums = {}
    for line in manifest_data.decode().splitlines():
        checksum, path = line.split(None, 1)
        if path in sums:
            raise ValueError("Duplicate path in official manifest")
        sums[path] = checksum
    ages = unique(
        csv.DictReader(
            io.StringIO(checked(age_file, sums["age-sex.csv"]).decode("utf-8-sig"))
        ),
        "Record",
    )
    ready = dataset / "experiment_ready/training_ready_v2"
    registry = unique(
        map(json.loads, checked(ready / "registry.jsonl", REGISTRY_SHA).splitlines()),
        "record_key",
    )
    held = [
        json.loads(line)
        for line in checked(ready / "held_records.jsonl", HELD_SHA).splitlines()
    ]
    held = unique((r for r in held if r["dataset_id"] == "PHYSIONET_2018"), "record_id")
    coverage = json.loads(checked(coverage_file, COVERAGE_SHA))[
        "reference_scope_receipts"
    ]["MESA_MrOS"]
    remaining = set(coverage["remaining_zero_based_batch_ids"])
    selected = sorted(registry)
    projected_keys = hashlib.sha256("\n".join(selected).encode()).hexdigest()
    if projected_keys != ORDER_SHA:
        raise ValueError("Published keys differ from the bound comparison plan")

    def has_receipt(index):
        return index // 64 not in remaining

    receipt_counts = Counter(
        registry[key]["dataset_id"] for i, key in enumerate(selected) if has_receipt(i)
    )
    if receipt_counts != coverage["verified_query_counts_by_source"]:
        raise ValueError("Mismatch with published cohort coverage")
    train_ids = {
        path.split("/")[1]
        for path in sums
        if path.startswith("training/") and path.endswith(".hea")
    }
    test_ids = {
        path.split("/")[1]
        for path in sums
        if path.startswith("test/") and path.endswith(".hea")
    }
    files_by_registry = defaultdict(list)
    for i, key in enumerate(selected):
        row = registry[key]
        if row["dataset_id"] == "PHYSIONET_2018":
            files_by_registry[row["source_registry"]].append((i, row))
    records = []
    files_by_extension = Counter()
    raw_signals = set()
    candidate_ids = set()
    event_references = Counter()
    for path, members in files_by_registry.items():
        digests = {row["source_registry_sha256"] for _, row in members}
        if len(digests) != 1:
            raise ValueError("Batch registry hashes disagree")
        source = unique(
            map(json.loads, checked(dataset / path, digests.pop()).splitlines()),
            "record_id",
        )
        for i, row in members:
            record_id = row["record_id"]
            item = source[record_id]
            if (
                row["source_signal_sha256"] != item["signal_sha256"]
                or record_id in candidate_ids
            ):
                raise ValueError("Adapted signal identity mismatch")
            candidate_ids.add(record_id)
            if item["dataset_id"] != "PHYSIONET_2018" or set(
                item["source_file_sha256"]
            ) != set(SUFFIXES):
                raise ValueError("Unexpected source identity or file set")
            for suffix in SUFFIXES:
                path_key = f"training/{record_id}/{record_id}{suffix}"
                if item["source_file_sha256"][suffix] != sums[path_key]:
                    raise ValueError(f"Original file digest mismatch: {path_key}")
                files_by_extension[suffix] += 1
            if [c["source_channel"] for c in item["channels"]] != [
                "AIRFLOW",
                "SaO2",
                "CHEST",
                "ABD",
            ]:
                raise ValueError("Unrecognized channel mapping")
            if (
                row["selected_reference"]
                not in {
                    "manual_WFDB_resp_events_stage_coverage_v1",
                    "manual_WFDB_resp_events_exclude_non_target_resp_v2",
                }
                or item["official_arousal_target_used_as_apnea_truth"] is not False
            ):
                raise ValueError("Unexpected respiratory event reference")
            event_references[row["selected_reference"]] += 1
            age = int(ages[record_id]["Age"])
            if age < 18:
                raise ValueError("Minor in candidate pool")
            raw_signals.add(item["source_file_sha256"][".mat"])
            records.append(
                dict(
                    record_id=record_id,
                    query_ordinal=i,
                    adult=True,
                    original_hashes_matched=4,
                    event_reference=row["selected_reference"],
                    mesa_mros_batch_receipt=has_receipt(i),
                    supervised_windows=row["supervised_windows"],
                    unique_supervised_target_seconds=row[
                        "unique_supervised_target_seconds"
                    ],
                )
            )
    if (
        not candidate_ids.isdisjoint(held)
        or not (candidate_ids | set(held)) <= train_ids
    ):
        raise ValueError(
            "Frozen candidate and held IDs do not reconcile with publisher training set"
        )
    unmatched = sorted(train_ids - candidate_ids - set(held))
    groups = Counter(tuple(r["rejection_reasons"]) for r in held.values())
    adult_ages = [int(ages[k]["Age"]) for k in candidate_ids]
    summary = dict(
        official_training_ids=len(train_ids),
        official_test_ids=len(test_ids),
        source_age_table_ids=len(ages),
        selected_adults=len(records),
        recorded_age_range=[min(adult_ages), max(adult_ages)],
        source_registry_batches=len(files_by_registry),
        original_sha256_matches=dict(files_by_extension),
        event_references=dict(event_references),
        distinct_original_signal_hashes=len(raw_signals),
        mesa_mros_receipt=sum(r["mesa_mros_batch_receipt"] for r in records),
        mesa_mros_pending=sum(not r["mesa_mros_batch_receipt"] for r in records),
        quality_held=len(held),
        quality_held_groups=[
            dict(reasons=list(reasons), n=n) for reasons, n in sorted(groups.items())
        ],
        official_training_ids_outside_both_registries=unmatched,
        source_sha256=digest(manifest_data),
        age_table_sha256=sums["age-sex.csv"],
        registry_sha256=REGISTRY_SHA,
        public_batch_coverage_sha256=COVERAGE_SHA,
        ordered_public_record_keys_sha256=projected_keys,
    )
    return summary, sorted(records, key=lambda r: r["query_ordinal"])


SUFFIXES = (".mat", ".hea", ".arousal", "-arousal.mat")
MANIFEST_SHA = "3af34948bcee480d4e34d6ed556f2e832e5234ddb17a4b0f964f0b28ddc47e8b"
REGISTRY_SHA = "190d41860106edb3d3a08a2908b60add218d5b148664810a6ca296280f49e476"
HELD_SHA = "7f150ba4cdc1f120c3280d55dee1c70fef8af14ba5381582364fd20210141061"
ORDER_SHA = "c8bc40d026703452d7264d8de9302fae1ef0f36849227b888c87022566f9fbac"
COVERAGE_SHA = "7aafbd49a5ad3dfa8c7b2975d62b43ebd124ff314de49037b9ce87574c381726"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="SleepFM-datasets/dataset directory")
    parser.add_argument("age_csv", type=Path)
    parser.add_argument("official_sha256sums", type=Path)
    parser.add_argument(
        "--coverage",
        type=Path,
        help="Optional alternate location of the archived public receipt",
    )
    parser.add_argument(
        "--rows",
        type=Path,
        help="Write the reproducible candidate-level JSONL to this path",
    )
    args = parser.parse_args()
    cover = (
        args.coverage or args.dataset / "catalog/two_tier/dedup_coverage_20261210.json"
    )
    result, rows = audit(args.dataset, args.age_csv, args.official_sha256sums, cover)
    if args.rows:
        args.rows.write_text(
            "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows),
            encoding="utf8",
            newline="\n",
        )
    print(json.dumps(result, indent=2))

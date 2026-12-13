"""Map archived complete batch receipts to the public, hash-pinned candidate registry."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY_SHA = "190d41860106edb3d3a08a2908b60add218d5b148664810a6ca296280f49e476"
SCOPES = {
    "shhs_main": (8080, "ec1ce1e668d0d178e71e245668d6a9583e25ecbe7a8f7284a22aa76ec2640a2d"),
    "shhs_extra": (541, "86786f1bdfd1bfaff3a035aac0a712a65e3b7dde8ad28be56c8c2521aa7cc181"),
    "mesa_mros": (5542, "5073913ad62a23703ba5271d5047ff17337b56518897bfd1b2b464a44e85debe"),
}


def verified_bytes(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected file digest: {path}")
    return data


def reconcile(registry, out):
    candidates = sorted(map(json.loads, verified_bytes(registry, REGISTRY_SHA).splitlines()),
                        key=lambda row: row["record_key"])
    keys = [row["record_key"] for row in candidates]
    assert len(keys) == len(set(keys)) == 1108
    coverage = {key: {} for key in keys}
    by_source = defaultdict(Counter)
    summary = {}
    for scope, (refs, digest) in SCOPES.items():
        receipt = json.loads(verified_bytes(HERE / "receipts" / (scope + ".json"), digest))
        assert receipt["exact_existing_cache_fingerprint_pairs"] == 0
        completed = set()
        pairs = 0
        for batch in receipt["batches"]:
            number = batch["batch"]
            start = number * 64
            count = min(64, len(keys) - start)
            assert 0 <= number < receipt["planned_batches"] and count == batch["query_records"]
            assert batch["complete_result_records"] == refs
            assert count * refs == batch["query_reference_pairs"]
            assert batch["candidate_peak_entries"] == batch["strong_candidate_peak_entries"] == 0
            assert number not in completed
            completed.add(number)
            pairs += count * refs
        assert receipt["completed_batches_verified"] == len(completed)
        assert receipt["covered_record_pairs"] == pairs
        summary[scope] = {"reference_views": refs, "exact_pairs_screened": len(keys) * refs,
                          "whole_record_exact_matches": 0, "template_pairs_receipted": pairs,
                          "candidates_with_template_receipt": pairs // refs,
                          "candidates_without_template_receipt": len(keys) - pairs // refs,
                          "candidate_peaks_in_receipted_batches": 0, "receipt_sha256": digest}
        for i, row in enumerate(candidates):
            key = row["record_key"]
            done = i // 64 in completed
            coverage[key][scope] = i // 64 if done else None
            by_source[row["dataset_id"]][scope] += int(done)
    out.mkdir(parents=True, exist_ok=True)
    records = [{"record_key": r["record_key"], "dataset_id": r["dataset_id"],
                "query_ordinal": i, "template_batch_by_scope": coverage[r["record_key"]]}
               for i, r in enumerate(candidates)]
    (out / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records),
                                       encoding="utf8", newline="\n")
    counts = Counter(r["dataset_id"] for r in candidates)
    data = {"registry_sha256": REGISTRY_SHA, "candidates": len(keys), "scopes": summary,
            "by_source": {k: {"nights": n, "template_receipted": dict(by_source[k])}
                          for k, n in counts.items()},
            "new_waveform_comparisons_in_this_reconciliation": 0, "new_strict_admissions": 0}
    (out / "coverage.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--registry", type=Path,
                     default=HERE.parents[2] / "experiment_ready/training_ready_v2/registry.jsonl")
    cli.add_argument("--out", type=Path, default=HERE)
    args = cli.parse_args()
    reconcile(args.registry, args.out)

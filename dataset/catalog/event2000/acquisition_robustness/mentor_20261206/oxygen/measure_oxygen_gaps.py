"""Count source oxygen gaps and their effect on annotated windows in all 30 OSASUD nights."""
import argparse
import hashlib
import json
from pathlib import Path

import h5py
import numpy as np


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def measure(row, native, plan, publication):
    if sha(native) != publication["publication_sha256"] or sha(plan) != row["source_plan_sha256"]:
        raise ValueError(f"Unverified source file or adapter plan for {row['record_key']}")
    with h5py.File(native, "r") as f:
        clock = f["time_since_record_start_ns"][:]
        oxygen = f["scalar/SpO2_"][:]
        missing = ~f["scalar_valid/SpO2_"][:] | ~np.isfinite(oxygen)
        invalid = missing | (oxygen <= 0) | (oxygen > 100)
        marks = f["labels/event"].asstr()[:]
    if not np.array_equal(clock, np.arange(len(clock), dtype="int64") * 10**9):
        raise ValueError("1 Hz source time grid changed")
    if not set(marks) <= {"NONE", "HYPOPNEA", "APNEA-OBSTRUCTIVE", "APNEA-CENTRAL", "APNEA-MIXED"}:
        raise ValueError("Unmapped native event labels")
    starts = np.arange(900, len(clock)-900-80+1, 10)
    if len(starts) != row["geometric_windows"]:
        raise ValueError("Geometric denominator changed")
    cumulative = np.r_[0, np.cumsum(invalid)]
    missing_in_context = cumulative[starts+80] != cumulative[starts]
    center = (marks != "NONE")[starts[:, None] + np.arange(40, 50)]
    positive = np.lib.stride_tricks.sliding_window_view(center, 5, axis=1).all(axis=2).any(axis=1)
    with np.load(plan, allow_pickle=False) as z:
        fixed_starts = z["input_starts_seconds"]
        available = np.isin(starts, fixed_starts)
        known = np.zeros(len(starts), dtype=bool)
        known[available] = z["v0_center_event_all_known"]
        if (not np.array_equal(starts[available], fixed_starts) or
            not np.array_equal(positive[known], z["v0_respiratory_target"][known[available]]) or
            known.sum() != row["supervised_windows"] or positive[known].sum() != row["positive_windows"]):
            raise ValueError("Frozen source windows or manual events differ from reconstructed labels")
    if np.any(available & missing_in_context):
        raise ValueError("Frozen input includes a missing source oxygen context")
    edges = np.flatnonzero(np.diff(missing, prepend=False, append=False))
    runs = edges[1::2] - edges[::2]
    other = ~available & ~missing_in_context
    return {
        "record_key": row["record_key"],
        "native_seconds": len(clock), "missing_oxygen_1Hz_seconds": int(missing.sum()),
        "other_invalid_oxygen_seconds": int((invalid & ~missing).sum()),
        "longest_missing_seconds": int(max(runs, default=0)),
        "geometric_windows": len(starts), "valid_input_windows": int(available.sum()),
        "known_windows": int(known.sum()), "signal_valid_reference_unknown_windows": int((available & ~known).sum()),
        "all_marked_positive_centers": int(positive.sum()), "known_positive_centers": int(positive[known].sum()),
        "missing_or_invalid_oxygen_contexts": int(missing_in_context.sum()),
        "marked_positive_in_oxygen_rejected_contexts": int(positive[missing_in_context].sum()),
        "remaining_excluded_contexts_after_oxygen": int(other.sum()),
        "marked_positive_in_other_excluded_contexts": int(positive[other].sum()),
        "coverage": float(available.mean()), "raw_sha256":publication["publication_sha256"],"plan_sha256":row["source_plan_sha256"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--native-dir", type=Path, required=True, help="Directory of relative-clock native HDF5 publications")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    catalog = args.dataset_root/"experiment_ready/training_ready_v2/ALL_RECORD_METRICS.jsonl"
    pub = args.dataset_root/"catalog/OSASUD_publication_map.jsonl"
    with catalog.open(encoding="utf8") as s:
        rows=[r for r in map(json.loads,s) if r["dataset_id"]=="OSASUD"]
    with pub.open(encoding="utf8") as s:
        mapping={r["patient"]:r for r in map(json.loads,s)}
    ids={r["record_id"].removeprefix("patient_") for r in rows}
    if ids != set(mapping) or len(rows) != len(ids) or len(rows)!=30:
        raise ValueError("OSASUD whole-source 30-night roster changed")
    results=[]
    for row in rows:
        rid=row["record_id"]
        results.append(measure(row,args.native_dir/(rid+".h5"),args.dataset_root/row["source_plan_path"],mapping[rid.removeprefix("patient_")]))

    def summary(records):
        sums={k:sum(r[k] for r in records) for k in
              ("native_seconds","missing_oxygen_1Hz_seconds","other_invalid_oxygen_seconds","geometric_windows","valid_input_windows","known_windows",
               "signal_valid_reference_unknown_windows","all_marked_positive_centers","known_positive_centers","missing_or_invalid_oxygen_contexts",
               "marked_positive_in_oxygen_rejected_contexts","remaining_excluded_contexts_after_oxygen","marked_positive_in_other_excluded_contexts")}
        return dict(nights=len(records),nights_with_missing_oxygen=sum(r["missing_oxygen_1Hz_seconds"]>0 for r in records),
                    longest_single_contiguous_missing_seconds=max((r["longest_missing_seconds"] for r in records),default=0),
                    nights_with_missing_oxygen_inside_eligible_grid=sum(r["missing_or_invalid_oxygen_contexts"]>0 for r in records),**sums)
    output={"source":"https://doi.org/10.6084/m9.figshare.19214289.v1","scope":"All 30 consecutively enumerated source recordings. Label observability only. Mindray bedside oxygen is exported at 1 Hz. Source missingness includes any publisher artifact rejection. Unavailable inputs receive no model predictions; physiological events beyond the available annotations are unknown.",
            "geometry":"Trim 900 s each end, full 80 s contexts, 10 s stride, known target when available, >=5 consecutive marked seconds in [40,50).",
            "published_data_map_sha256":sha(pub),"frozen_metrics_sha256":sha(catalog),"overall":summary(results),
            "by_record_coverage":{"at_least_80pct":summary([r for r in results if r["coverage"]>=.8]),"70_to_under_80pct":summary([r for r in results if .7<=r["coverage"]<.8]),"below_70pct":summary([r for r in results if r["coverage"]<.7])},
            "source_record_and_plan_sha256_list_digest":hashlib.sha256(json.dumps(sorted((r["record_key"],r["raw_sha256"],r["plan_sha256"]) for r in results),separators=(",",":")).encode()).hexdigest()}
    args.output.write_bytes((json.dumps(output,indent=2,allow_nan=False)+"\n").encode())


if __name__=="__main__":
    main()

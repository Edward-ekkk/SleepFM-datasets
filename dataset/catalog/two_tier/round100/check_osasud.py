"""Compare the public OSASUD v1 Parquet export to the archived native TimeBase reference.

Run in the repository with pyarrow and numpy. No pickle reads. The report contains
relative counts and hashes only. Inputs must be the uncompressed Parquet files.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq


def digest(value):
    return sha256(np.asarray(value, dtype="<f4").tobytes()).hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def checked_pair(sec, wave_path, row, reference, root):
    wave = pq.read_table(wave_path, columns=["patient", "timestamp_datetime", "PSG_Flow", "PSG_Thorax", "PSG_Abdomen"])
    if not sec["patient"].equals(wave["patient"]) or not sec["timestamp_datetime"].equals(wave["timestamp_datetime"]):
        raise ValueError("Numeric patient key and time must match exactly")
    dt = sec["timestamp_datetime"].to_numpy().astype("datetime64[ns]").astype(np.int64)
    n = row["duration_seconds"]
    if n != len(dt) or n != reference["record_duration_seconds"] or np.any(np.diff(dt) != 10**9):
        raise ValueError("Expected archived duration and consecutive one-second bins")
    native = {}
    valid = np.ones(n, dtype=bool)
    invalid = {}
    for field in row["channels"]:
        role = field["canonical_channel"]
        hz = field["native_fs_hz"]
        if role == "SpO2":
            values = sec["SpO2(%)"].to_numpy()
            good = np.isfinite(values) & (values > 0) & (values <= 100)
        else:
            vector = wave[field["source_channel"]].combine_chunks()
            if vector.null_count or np.any(vector.value_lengths().to_numpy() != hz):
                raise ValueError("Invalid native row length")
            values = vector.flatten().to_numpy()
            good = np.isfinite(values)
        if len(values) != hz * n:
            raise ValueError("Invalid native dimension")
        valid &= good.reshape(n, hz).all(axis=1)
        native[role] = digest(values) == field["native_float32_sha256"]
        invalid[role] = int((~good).sum())
    intervals = root / row["source_intervals_path"]
    if sha256(intervals.read_bytes()).hexdigest() != row["source_intervals_sha256"]:
        raise ValueError("Unexpected interval reference")
    actual = sec["event"].to_numpy()
    mismatches = stop = 0
    for evt in read_jsonl(intervals):
        a, b = evt["start_sample32"], evt["end_sample32"]
        if a != stop or a % 32 or b % 32 or b <= a or b > n * 32 or not evt["known"]:
            raise ValueError("Unknown, discontinuous or fractional labels")
        mismatches += int((actual[a // 32:b // 32] != evt["native_type"]).sum())
        stop = b
    if stop != n * 32:
        raise ValueError("Incomplete label axis")
    positive = actual != "NONE"
    anomaly_errors = int(np.count_nonzero(positive != sec["anomaly"].to_numpy()))
    # For these records all native non-oximetry samples are finite. The resampling
    # boundary invalidation lies outside the 900 s trim. No interpolation across gaps.
    if any(invalid[c] for c in ("Flow", "Thor", "Abdo")):
        raise ValueError("Unexpected missing waveform. Full FIR validity propagation required")
    starts = np.arange(900, n - 900 - 80 + 1, 10)
    bad = np.r_[0, np.cumsum(~valid)]
    usable = starts[bad[starts] == bad[starts + 80]]
    # Source labels are constant inside each second. Five contiguous seconds
    # are equivalent to 160 consecutive positive 32 Hz samples in the center.
    center = positive[usable[:, None] + np.arange(40, 50)]
    y = np.lib.stride_tricks.sliding_window_view(center, 5, axis=1).all(axis=2).any(axis=1)
    windows = dict(geometric_windows=len(starts), supervised_windows=len(usable),
                   positive_windows=int(y.sum()), negative_windows=int((~y).sum()),
                   unique_supervised_target_seconds=len(usable)*10)
    same = all(reference[k] == v for k, v in windows.items())
    return dict(record=row["record_id"], seconds=n, duplicate_or_missing_seconds=0,
                native_channel_equal=native, invalid_native_samples=invalid,
                label_second_mismatches=mismatches, anomaly_mismatches=anomaly_errors,
                window_counts_equal=same, prior_quality_pass=reference["quantitative_quality_pass"],
                event_labels=dict(Counter(actual.tolist())), **windows)


def run(root, table, files):
    from pyarrow import compute as pc
    registry = root / "experiment_ready/remaining_v1/registry.jsonl"
    records = {int(t["record_id"].split("_")[-1]): t for t in read_jsonl(registry) if t["dataset_id"] == "OSASUD"}
    ref = {int(t["record_key"].split("_")[-1]): t for t in read_jsonl(Path(__file__).resolve().parent.parent / "round060/osasud.jsonl")}
    seconds = pq.read_table(table, columns=["patient", "timestamp_datetime", "SpO2(%)", "event", "anomaly"])
    if set(ref) != set(records) or set(map(str, records)) != set(pc.unique(seconds["patient"]).to_pylist()):
        raise ValueError("Patient keys differ")
    rows = []
    for i in sorted(records):
        sec = seconds.filter(pc.equal(seconds["patient"], str(i)))
        rows.append(checked_pair(sec, files[i], records[i], ref[i], root))
    return dict(patients=len(rows), seconds=sum(t["seconds"] for t in rows),
                native_vector_matches=sum(sum(t["native_channel_equal"].values()) for t in rows),
                label_second_mismatches=sum(t["label_second_mismatches"] for t in rows),
                anomaly_mismatches=sum(t["anomaly_mismatches"] for t in rows),
                matching_window_records=sum(t["window_counts_equal"] for t in rows),
                prior_quality_pass=sum(t["prior_quality_pass"] for t in rows),
                rows=rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mirror", type=Path, help="Folder containing osasud_1hz.parquet and waveforms/")
    ap.add_argument("--dataset", type=Path, default=Path(__file__).resolve().parents[3])
    args = ap.parse_args()
    files = {i: args.mirror / "waveforms" / f"patient_{i}.parquet" for i in range(1, 31)}
    print(json.dumps(run(args.dataset, args.mirror / "osasud_1hz.parquet", files), indent=2))

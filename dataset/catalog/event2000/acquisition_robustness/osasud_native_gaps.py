"""Audit real missing SpO2 and event-window observability on the two fixed OSASUD nights."""

import argparse
import hashlib
import json
from pathlib import Path

import h5py
import numpy as np


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def analyze(row, data_dir, dataset, publication_map):
    rid = row["record_id"]
    native = data_dir / (rid + ".h5")
    pid = rid.split("_")[-1]
    if sha(native) != publication_map[pid]["publication_sha256"]:
        raise ValueError(f"Native numeric export failed its checksum for {rid}")
    plan = dataset / row["source_plan_path"]
    if sha(plan) != row["source_plan_sha256"]:
        raise ValueError(f"Adapter plan failed its checksum for {rid}")
    with h5py.File(native, "r") as handle:
        times = handle["time_since_record_start_ns"][:]
        sat = handle["scalar/SpO2_"][:]
        null = ~handle["scalar_valid/SpO2_"][:] | ~np.isfinite(sat)
        bad = null | (sat <= 0) | (sat > 100)
        labels = handle["labels/event"].asstr()[:]
    if not np.array_equal(times, np.arange(len(times), dtype="int64") * 10**9):
        raise ValueError("The native 1 Hz time axis is discontinuous")
    if not set(labels) <= {"NONE", "HYPOPNEA", "APNEA-OBSTRUCTIVE", "APNEA-CENTRAL", "APNEA-MIXED"}:
        raise ValueError("Unknown labels in native event data")
    starts = np.arange(900, len(times) - 900 - 80 + 1, 10)
    cumulative = np.r_[0, np.cumsum(bad)]
    usable = cumulative[starts + 80] == cumulative[starts]
    centers = (labels != "NONE")[starts[:, None] + np.arange(40, 50)]
    targets = np.lib.stride_tricks.sliding_window_view(centers, 5, axis=1).all(axis=2).any(axis=1)
    with np.load(plan, allow_pickle=False) as fixed:
        if not (np.array_equal(starts[usable], fixed["input_starts_seconds"]) and
                np.array_equal(targets[usable], fixed["v0_respiratory_target"]) and
                fixed["v0_center_event_all_known"].all()):
            raise ValueError("Observed oxygen gaps or native event centers do not reproduce the frozen plan")
    edges = np.flatnonzero(np.diff(null, prepend=False, append=False))
    runs = edges[1::2] - edges[::2]
    return {"record_key":row["record_key"], "source_export_sha256":sha(native), "plan_sha256":sha(plan),
            "file_seconds":len(times), "native_missing_1Hz_oxygen_seconds":int(null.sum()),
            "other_invalid_oxygen_seconds":int((bad & ~null).sum()), "missing_runs":len(runs),
            "longest_missing_oxygen_seconds":int(max(runs, default=0)),
            "geometric_windows":len(starts), "four_channel_valid_windows":int(usable.sum()),
            "excluded_windows_explained_by_oxygen":int((~usable).sum()),
            "positive_centers_among_available":int(targets[usable].sum()),
            "positive_centers_among_unavailable":int(targets[~usable].sum()),
            "all_published_input_starts_and_targets_reproduced": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("native_h5_dir", type=Path, help="Published de-identified native numeric OSASUD exports")
    parser.add_argument("dataset_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.manifest.read_bytes())["records"]
    with (args.dataset_root / "catalog/OSASUD_publication_map.jsonl").open(encoding="utf8") as stream:
        mapping = {r["patient"]: r for r in map(json.loads, stream)}
    results = [analyze(r, args.native_h5_dir, args.dataset_root, mapping) for r in rows if r["dataset_id"] == "OSASUD"]
    report = {"source": "https://doi.org/10.6084/m9.figshare.19214289.v1",
              "scope": "Mindray oxygen is exported at 1 Hz. Missing values may include source artifact suppression. Cause of each missing interval is unknown. Performance on the unavailable intervals cannot be measured with the four-input model.",
              "records":results}
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()

"""Verify source EDF/TXT and rebuild model-facing labels for all five PSG-IPA respiratory nights."""
import argparse
from collections import defaultdict
import csv
from datetime import datetime
from decimal import Decimal
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump(path, data):
    path.write_bytes((json.dumps(data, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def verify_text(path, header_clock, annotations):
    """Read source wall-clock timestamps, including midnight; exported numeric onset is rounded."""
    origin = datetime.strptime(header_clock.decode("ascii"), "%d.%m.%y%H.%M.%S")
    source, export = defaultdict(list), defaultdict(list)
    for row in annotations:
        source[row["label"], row["linked_channel"]].append(
            (Decimal(row["onset_decimal_seconds"]), Decimal(row["duration_decimal_seconds"])))
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, skipinitialspace=True):
            stamp = row["Date"].strip() + " " + row["Time"].strip()
            fmt = "%d.%m.%y %H.%M.%S.%f" if len(row["Time"].strip().split(".")) == 4 else "%d.%m.%y %H.%M.%S"
            onset = Decimal(str((datetime.strptime(stamp, fmt) - origin).total_seconds()))
            export[row["Annotation"].strip(), row["Linked channel"].strip()].append((onset, Decimal(row["Duration"])))
    require(source.keys() == export.keys(), "EDF/TXT label/channel sets")
    for key, intervals in source.items():
        require(len(intervals) == len(export[key]), "EDF/TXT count")
        for (onset, duration), (t, d) in zip(sorted(intervals), sorted(export[key])):
            require(abs(onset-t) <= Decimal(".00051"), "EDF/TXT onset")
            rounded = Decimal(format(float(duration), ".6g"))
            require(abs(duration-d) <= Decimal(".0000011") or abs(rounded-d) <= Decimal(".00000001"), "EDF/TXT duration")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ["source-root", "dataset-root", "protocol", "private-dir", "output"]:
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    raw, dataset, private = a.source_root, a.dataset_root.resolve(), a.private_dir
    private.mkdir(parents=True, exist_ok=True)
    protocol = json.loads(a.protocol.read_bytes())
    ready = dataset / "experiment_ready"
    module_path = ready / "additional_v1/build_sources.py"
    registry_path = module_path.with_name("registry.jsonl")
    index_path = raw / "SHA256SUMS.txt"
    for path, field in [(index_path, "source_checksums_sha256"), (registry_path, "registry_sha256"),
                        (module_path, "adapter_sha256"), (ready / "common.py", "common_sha256")]:
        require(sha(path) == protocol[field], "version binding " + str(path))
    spec = importlib.util.spec_from_file_location("ipa_source_adapter", module_path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    checksums = {line.split(maxsplit=1)[1].lstrip("*"): line.split(maxsplit=1)[0]
                 for line in index_path.read_text().splitlines()}
    registry = {r["record_id"]: r for r in adapter.rows(registry_path)
                if r["dataset_id"] == "PSG_IPA" and r["task"] == "Resp_events"}
    require(set(registry) == set(protocol["eligible_nights"]), "complete five-night roster")
    records = []
    for rid in protocol["eligible_nights"]:
        row = registry[rid]
        original = raw / row["source_file"]
        require(sha(original) == checksums[row["source_file"]] == row["source_signal_sha256"], "source EDF checksum")
        signal_path, plan_path = dataset / row["signal_path"], dataset / row["plan_path"]
        require(sha(signal_path) == row["signal_sha256"] and sha(plan_path) == row["plan_sha256"], "registered inputs")
        channels = row["channels"]
        require([c["canonical_channel"] for c in channels] == ["Flow", "SpO2", "Thor", "Abdo"], "channel order")
        native, good, checked_channels, clock = adapter.psg_signals(original, {
            "four_channel_mapping": {c["canonical_channel"]: c["source_channel"] for c in channels},
            "full_signal_qc": {"channels": [{"name": c["source_channel"], "samples": c["native_samples"],
                                           "sampling_hz": c["native_fs_hz"]} for c in channels]}})
        require(checked_channels == channels, "source ADC hashes, QC, native rates")
        rebuilt, valid1, _ = adapter.normalization(native, good)
        with np.load(signal_path, allow_pickle=False) as signal:
            require(np.array_equal(rebuilt, signal["x"], equal_nan=True) and np.array_equal(valid1, signal["signal_valid_1s"]),
                    "normalized source parity")
        starts, _ = adapter.strict_starts(valid1, rebuilt)
        require(len(starts) == row["strict_inference_windows"], "strict input count")
        n = native.shape[1]
        geometric = np.arange(900, n // 32 - 900 - 80 + 1, 10, dtype=np.int64)
        # A channel can invalidate the same context as another channel. Count all 16 disjoint combinations.
        channel_mask_code = np.zeros(len(geometric), dtype=np.uint8)
        for index in range(4):
            valid_seconds = (good[index] & np.isfinite(rebuilt[index])).reshape(-1, 32).all(axis=1)
            invalid_prefix = np.r_[0, np.cumsum(~valid_seconds, dtype=np.int64)]
            channel_mask_code |= ((invalid_prefix[geometric+80] != invalid_prefix[geometric]).astype(np.uint8) << index)
        require(np.array_equal(geometric[channel_mask_code == 0], starts), "channel-specific context mask")
        del rebuilt, native, good
        keep = np.searchsorted(geometric, starts)
        require(np.array_equal(geometric[keep], starts), "source clock")
        raters, full_labels, sleep_context = [], [], None
        references = {v["reference"]: v for v in row["references"] if v["reference"].startswith("manual:")}
        require(set(references) == {f"manual:{i}" for i in protocol["manual_scorer_ids"]}, "manual references")
        with np.load(plan_path, allow_pickle=False) as plan:
            require(np.array_equal(plan["input_starts_seconds"], starts), "registered strict clock")
            for expert in protocol["manual_scorer_ids"]:
                name = f"Resp_events/Annotations/manual/{rid}_manual_scorer{expert}"
                afile, tfile = name + ".edf", name + ".txt"
                require(sha(raw / afile) == checksums[afile] and sha(raw / tfile) == checksums[tfile], "manual file hash")
                annotations, aclock, blocks = adapter.decimal_tals(raw / afile)
                times = [Decimal(v) for v in blocks]
                require(aclock == clock and times and times[0] == 0 and times == sorted(times)
                        and all(0 <= t <= Decimal(n)/32 for t in times), "annotation offsets")
                verify_text(raw / tfile, clock, annotations)
                context = sorted((v["label"], v["start_sample32"], v["end_sample32"]) for v in annotations
                                 if v["label"] in adapter.STAGES or v["label"] in {"Lights on", "Lights off"})
                if sleep_context is None:
                    sleep_context = context
                require(context == sleep_context, "fixed clinical stages and lights across scorers")
                labels = adapter.reference_plan(annotations, geometric, n)[0]["respiratory_target"]
                prefix = references[f"manual:{expert}"]["array_prefix"]
                require(np.array_equal(labels[keep], plan[prefix + "respiratory_target"])
                        and np.array_equal(labels[keep] >= 0, plan[prefix + "center_event_all_known"]),
                        "raw TAL vs registered plan")
                full_labels.append(labels)
                events = [v for v in annotations if v["label"].lower() in adapter.POSITIVE]
                raters.append({"scorer": expert, "manual_edf_sha256": checksums[afile], "manual_txt_sha256": checksums[tfile],
                               "raw_tal_count": len(annotations), "positive_annotation_rows": len(events),
                               "unique_positive_intervals": len({(v["start_sample32"], v["end_sample32"], v["label"]) for v in events}),
                               "geometric_sleep_known": int((labels >= 0).sum()), "geometric_sleep_known_positive": int((labels == 1).sum()),
                               "signal_valid_sleep_known": int((labels[keep] >= 0).sum()), "signal_valid_sleep_known_positive": int((labels[keep] == 1).sum())})
        full_labels = np.stack(full_labels)
        common = (full_labels >= 0).all(axis=0)
        labels = full_labels[:, keep]
        common_retained = common[keep]
        geometric_votes = full_labels[:, common].sum(axis=0)
        masks_in_sleep = channel_mask_code[common]
        mask_votes = np.zeros((16, 13), dtype=np.int64)
        np.add.at(mask_votes, (masks_in_sleep, geometric_votes), 1)
        package = private / (rid + ".labels.npz")
        np.savez_compressed(package, starts=starts, manual_targets=labels)
        votes = labels[:, common_retained].sum(axis=0)
        records.append({
            "record_key": row["person_group_id"], "record_id": rid, "source_signal_sha256": row["source_signal_sha256"],
            "normalized_signal_sha256": row["signal_sha256"], "plan_sha256": row["plan_sha256"],
            "private_label_package_sha256": sha(package), "channels": checked_channels,
            "recording_seconds": n // 32, "geometric_centers": len(geometric), "signal_valid_centers": len(starts),
            "geometric_common_sleep_known": int(common.sum()), "strict_common_sleep_known": int(common_retained.sum()),
            "signal_valid_but_not_common_sleep_known": int((~common_retained).sum()),
            "per_rater_known_masks_identical": bool(np.all((full_labels >= 0) == common)),
            "clinical_stage_and_lights_intervals_identical": True,
            "geometric_center_counts_by_invalid_channel_bitmask_0_to_15": np.bincount(channel_mask_code, minlength=16).tolist(),
            "geometric_common_sleep_known_counts_by_invalid_channel_bitmask_and_positive_votes_0_to_12": mask_votes.tolist(),
            "label_vote_histogram_0_to_12_on_common_centers": np.bincount(votes, minlength=13).tolist(), "ratings": raters})
        print(rid, len(geometric), len(starts), int(common_retained.sum()), flush=True)
    dump(a.output, {"status": "COMPLETE", "protocol_sha256": sha(a.protocol), "records": records})


if __name__ == "__main__":
    main()

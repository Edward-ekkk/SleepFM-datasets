"""Check the two author exports, e.g. python audit_timpel_originals.py --data-dir data."""
import argparse
from collections import Counter
from dataclasses import fields
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from timpel_native_reader import TimpelBlock, read_blocks


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "dataset/catalog/two_tier/round031/ZENODO_17423608_primary.json"
PREFLIGHT = ROOT / "dataset/catalog/two_tier/round033/TIMPEL_PREFIX_PREFLIGHT.json"
OUT = ROOT / "dataset/catalog/two_tier/round034"
CACHE = ROOT / "private_cache/two_tier_round034/EITPROCESSING"
AUX_NAMES = [field.name for field in fields(TimpelBlock)][3:]


def checksum(path, algorithm):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def write_report(directory, name, report):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    temp.replace(path)


def count_values(array):
    values, counts = np.unique(array, return_counts=True)
    return {float(value): int(count) for value, count in zip(values, counts)}


def audit_signal(path):
    aux = {key: Counter() for key in AUX_NAMES}
    frames = checks = invalid_pixels = blank_frames = all_zero_images = 0
    minima = np.full((32, 32), np.inf)
    maxima = np.full((32, 32), -np.inf)
    flow_first = flow_last = None
    longest_zero_run = trailing_zeros = flow_changes = 0
    previous_flow = None
    with path.open("rb") as independent:
        for block in read_blocks(path):
            count = len(block.nominal_seconds)
            matrix = np.column_stack([getattr(block, key) for key in AUX_NAMES])
            if not np.isfinite(matrix).all() or np.isinf(block.image).any():
                raise ValueError("Unexpected nonfinite auxiliary value or infinite EIT pixel")
            reference = np.empty_like(matrix)
            for index in range(count):
                row = independent.readline()
                reference[index] = [float(v) for v in row.rsplit(b",", 6)[1:]]
                if (frames + index) % 1000 == 0:
                    pixels = np.array([float(v) for v in row.split(b",")[:1024]]).reshape(32, 32)
                    pixels[pixels == -1000] = np.nan
                    np.testing.assert_equal(pixels, block.image[index])
                    checks += 1
            np.testing.assert_array_equal(matrix, reference)
            np.testing.assert_array_equal(block.nominal_seconds, np.arange(frames, frames + count) / 50)
            for col, name in enumerate(AUX_NAMES):
                aux[name].update(count_values(matrix[:, col]))
            finite = np.isfinite(block.image)
            valid_count = finite.sum(axis=(1, 2))
            invalid_pixels += int((~finite).sum())
            blank_frames += int((valid_count == 0).sum())
            all_zero_images += int(((np.nansum(abs(block.image), axis=(1, 2)) == 0) & (valid_count > 0)).sum())
            minima = np.minimum(minima, np.where(finite, block.image, np.inf).min(axis=0))
            maxima = np.maximum(maxima, np.where(finite, block.image, -np.inf).max(axis=0))
            active = np.flatnonzero(block.flow != 0.0)
            flow_changes += int(np.count_nonzero(np.diff(block.flow)))
            if previous_flow is not None:
                flow_changes += int(previous_flow != block.flow[0])
            previous_flow = block.flow[-1]
            if active.size:
                longest_zero_run = max(longest_zero_run, trailing_zeros + int(active[0]))
                if active.size > 1:
                    longest_zero_run = max(longest_zero_run, int(np.diff(active).max()) - 1)
                trailing_zeros = count - 1 - int(active[-1])
                if flow_first is None:
                    flow_first = frames + int(active[0])
                flow_last = frames + int(active[-1])
            else:
                trailing_zeros += count
            longest_zero_run = max(longest_zero_run, trailing_zeros)
            frames += count
        if independent.read(1):
            raise ValueError("Independent pass has unconsumed rows")
    summaries = {}
    for name, counts in aux.items():
        if sum(counts.values()) != frames:
            raise ValueError(f"Unexpected sample count for {name}")
        summaries[name] = {"minimum": min(counts), "maximum": max(counts),
                           "distinct_values": len(counts), "zeros": counts[0.0],
                           "nonzero_samples": frames - counts[0.0],
                           "one_samples": counts[1.0], "raw_minus_1000_samples": counts[-1000.0]}
        if name.endswith("_marker"):
            summaries[name]["counts_by_code"] = dict(sorted(counts.items()))
    return {"name": path.name, "frames": frames, "nominal_duration_s": frames / 50,
            "last_nominal_timestamp_s": (frames - 1) / 50, "columns_per_frame": 1030,
            "masked_pixel_values": invalid_pixels, "all_pixels_masked_frames": blank_frames,
            "all_available_pixels_zero_frames": all_zero_images,
            "pixel_locations_ever_finite": int(np.isfinite(minima).sum()),
            "pixel_locations_with_time_variation": int((maxima > minima).sum()),
            "auxiliary": summaries, "first_nonzero_flow_frame": flow_first,
            "last_nonzero_flow_frame": flow_last,
            "flow_adjacent_changes": flow_changes, "flow_longest_exact_zero_run_frames": longest_zero_run,
            "flow_positive_frames": sum(n for v, n in aux["flow"].items() if v > 0),
            "flow_negative_frames": sum(n for v, n in aux["flow"].items() if v < 0),
            "auxiliary_samples_parsed_independently": frames * 6,
            "whole_pixel_frames_independently_compared": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=CACHE,
                        help="Directory containing the two original Timpel .txt files")
    parser.add_argument("--output-dir", type=Path, default=None,
                        help="Optional directory for the reports; nonproject input defaults to stdout only")
    args = parser.parse_args()
    data_dir = args.data_dir.resolve()
    cache_mode = data_dir == CACHE.resolve()
    output_dir = args.output_dir if args.output_dir is not None else (OUT if cache_mode else None)
    primary = json.loads(SOURCE.read_text("utf8"))
    preflight = json.loads(PREFLIGHT.read_text("utf8"))
    files = {item["key"]: item for item in primary["files"]}
    receipts = []
    observed = []
    for prefix in preflight["files"]:
        file = files[prefix["name"]]
        name = file["key"]
        if not re.fullmatch(r"timpel_healthy_volunteer_[12]\.txt", name):
            raise ValueError(f"Unexpected filename: {name}")
        path = data_dir / name
        candidate = path.with_suffix(".txt.part") if cache_mode and not path.exists() else path
        if candidate.stat().st_size != file["size"]:
            raise ValueError(f"Incomplete download: {name}")
        if "md5:" + checksum(candidate, "md5") != file["checksum"]:
            raise ValueError(f"Official checksum mismatch: {name}")
        with candidate.open("rb") as stream:
            digest = hashlib.sha256(stream.read(prefix["prefix_bytes"])).hexdigest()
            if digest != prefix["prefix_sha256"]:
                raise ValueError(f"Preflight prefix mismatch: {name}")
        if candidate != path:
            candidate.rename(path)
        location = {"cache_path": path.relative_to(ROOT).as_posix()} if cache_mode else {"filename_in_data_dir": name}
        receipts.append({"name": name, "source_url": file["links"]["self"], "bytes": file["size"],
                         "official_md5_verified": file["checksum"], "sha256": checksum(path, "sha256"),
                         "prefix_sha256_verified": digest, **location})
        observed.append(audit_signal(path))
    if len(observed) != 2 or len(set(r["sha256"] for r in receipts)) != 2:
        raise ValueError("Expected two distinct author exports")
    manifest = {"date": "2026-12-10", "zenodo_record": 17423608,
                  "official_manifest_sha256": checksum(SOURCE, "sha256"),
                  "license": primary["metadata"]["license"]["id"],
                  "storage": "Project cache" if cache_mode else "Local input directory", "files": receipts}
    audit = {"date": "2026-12-10", "author_reader_git_blob": preflight["format_reference_git_blob"],
                  "timing": "Frame index / nominal 50 Hz, no recorded per-frame timestamps.",
                  "pressure_flow_volume_units_as_named_in_author_reader": ["cmH2O", "L/s", "L"],
                  "physical_scale_independently_calibrated": False,
                  "field_interpretation": "The author reader maps -1000 to missing in pixels only. Auxiliary -1000 values remain raw with unconfirmed meaning. Zero flow can be breathing physiology, disconnection, an inactive channel or another device state; zeros alone do not identify dropouts or apneas.",
                  "sensor_type_nasal_pressure_or_thermistor_confirmed": False,
                  "sampling_setting": "Timpel Enlight, healthy volunteers semi-recumbent, stable breathing and movement artefacts described by provider. Artefact intervals lack timed ground truth.",
                  "inputs_available": "32x32 EIT image and the six export columns evaluated per file below.",
                  "channels_missing_for_timebase": ["thoracic effort belt", "abdominal effort belt", "SpO2"],
                  "manual_sleep_respiratory_events": False, "model_admissions": 0, "files": observed}
    if output_dir is not None:
        write_report(output_dir, "TIMPEL_download_manifest.json", manifest)
        write_report(output_dir, "TIMPEL_native_audit.json", audit)
    print(json.dumps({"manifest": manifest, "audit": audit}, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""Reproduce the per-file audit of the public Sentec v1 example recordings."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np

from sentec_zri_reader import read_sentec_zri


REPO = Path(__file__).resolve().parents[2]
ROUND = REPO / "dataset/catalog/two_tier/round032"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def direct_field_digest(path):
    """Independently stream native field bytes; skip non-target fields by length."""
    images = hashlib.sha256()
    ticks = hashlib.sha256()
    stamps = hashlib.sha256()
    frames = 0
    with path.open("rb") as src:
        assert src.read(1) == b"\x01"
        while header := src.read(10):
            stamp, domain, count = struct.unpack("<QBB", header)
            for _ in range(count):
                key, length = struct.unpack("<BH", src.read(3))
                payload = src.read(length)
                assert len(payload) == length
                if domain == 16 and key == 5:
                    assert length == 4098 and payload[:2] == b"\x20\x20"
                    images.update(payload[2:])
                    stamps.update(stamp.to_bytes(8, "little"))
                    frames += 1
                if domain == 16 and key == 0:
                    assert length == 4
                    ticks.update(payload)
    return [images.hexdigest(), ticks.hexdigest(), stamps.hexdigest(), frames]


def audit_file(path, receipt):
    model = read_sentec_zri(path)
    raw, ticks, stamps = model.raw_pixels, model.measurement_ticks_us, model.frame_packet_timestamps
    assert path.stat().st_size == receipt["bytes"]
    file_hash = digest(path.read_bytes())
    assert file_hash == receipt["sha256"]
    hashes = [digest(raw), digest(ticks), digest(stamps), len(ticks)]
    assert hashes == direct_field_digest(path)
    elapsed = model.relative_seconds()
    converted = model.pixel_impedance
    assert np.array_equal(converted.view("<u4"), raw.view("<u4") ^ np.uint32(1 << 31))
    step = np.diff(ticks.astype(np.int64))
    packet_step = np.diff(stamps.astype(np.int64))
    finite = np.isfinite(raw)
    rate = 1e6 / float(np.median(step))
    per_frame = {digest(img) for img in raw}
    report = {
        "file": path.name, "file_sha256": file_hash, "bytes": path.stat().st_size, "version": 1,
        "packets": len(model.all_packet_timestamps), "paired_images_and_ticks": len(ticks),
        "shape": list(raw.shape), "pixels_total": raw.size, "pixels_finite": int(finite.sum()),
        "finite_range": [float(raw[finite].min()), float(raw[finite].max())],
        "configured_frequency_values_hz": list(model.configured_frequencies_hz),
        "cadence_from_median_tick_interval_hz": rate,
        "device_ticks_us_first_last": [int(ticks[0]), int(ticks[-1])],
        "tick_delta_us_min_median_max": [int(step.min()), float(np.median(step)), int(step.max())],
        "tick_delta_over_1_5x_median_count": int((step > 1.5 * np.median(step)).sum()),
        "tick_delta_under_0_5x_median_count": int((step < 0.5 * np.median(step)).sum()),
        "frame_packet_timestamps_first_last_raw": [int(stamps[0]), int(stamps[-1])],
        "repeated_frame_packet_timestamps": int((packet_step == 0).sum()),
        "reversed_frame_packet_timestamps": int((packet_step < 0).sum()),
        "within_file_elapsed_seconds": float(elapsed[-1]),
        "unique_raw_images": len(per_frame), "duplicate_image_occurrences": len(ticks)-len(per_frame),
        "signed_view_all_pixel_bits_match_sign_flip": True,
        "image_bytes_sha256": hashes[0], "tick_bytes_sha256": hashes[1], "paired_packet_timestamps_sha256": hashes[2],
        "independent_stream_vs_decoded_array_hashes_match": True,
    }
    return report, per_frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, help="Directory with the four original .zri files")
    parser.add_argument("--output", type=Path, default=ROUND / "SENTEC_native_audit.json")
    args = parser.parse_args()
    manifest = json.loads((ROUND / "SENTEC_download_manifest.json").read_text(encoding="utf8"))
    results = {}
    ids = {}
    for item in sorted(manifest["files"], key=lambda r: r["name"]):
        name = item["name"]
        if args.data_dir:
            path = args.data_dir / name
        else:
            path = REPO / item["cache_path"]
            if not path.exists():
                path = REPO / "dataset/partially_compatible/EITPROCESSING_TEST_17423608/data" / name
        results[name], ids[name] = audit_file(path, item)
    pairs = []
    for group in [1, 2]:
        name_a, name_b = [f"sentec_healthy_volunteer_{group}{part}.zri" for part in "ab"]
        end = results[name_a]["device_ticks_us_first_last"][-1]
        start = results[name_b]["device_ticks_us_first_last"][0]
        pairs.append({"group": group, "split_files": [name_a, name_b],
                      "device_elapsed_from_last_a_to_first_b_seconds": (start-end)/1e6,
                      "identical_frame_hashes_across_parts": len(ids[name_a] & ids[name_b])})
    report = {
        "status": "PASS_NATIVE_EIT_ONLY",
        "source_doi": "10.5281/zenodo.17423608",
        "author_decoder_git_blob": "5a252eda26284b063c91e461ab919e81e618007a",
        "verification_method": "Full-file packet decode compared bit for bit (via SHA-256) with a second streaming scan of encoded image, measurement-tick and frame packet timestamp fields. Author source used for layout and display-sign convention; author package not executed.",
        "schema": "ZRI v1, no per-frame quality byte in this version, packets preserve raw unsigned stamps of unspecified epoch; 32x32 float32 EIT image, device tick in microseconds.",
        "source_protocol": "Sentec LuMon, semi-recumbent healthy volunteer, relatively stable breathing, two recordings each split into a and b according to Zenodo description.",
        "interpretation": "Acquisition and within-file EIT cadence analyses only. Preserve observed gaps at a/b boundaries; frames have no manual respiratory event or sleep label. No synchronized TimeBase airflow, thorax, abdomen and SpO2.",
        "files": list(results.values()), "split_recording_groups": pairs,
        "total_frames": sum(v["paired_images_and_ticks"] for v in results.values()),
        "distinct_file_sha256": len({v["file_sha256"] for v in results.values()}),
        "identical_raw_frame_hashes_between_recording_groups": len(
            (ids[pairs[0]["split_files"][0]] | ids[pairs[0]["split_files"][1]]) &
            (ids[pairs[1]["split_files"][0]] | ids[pairs[1]["split_files"][1]])),
        "independent_subject_count": None, "training_admissions_added": 0,
        "file_and_frame_hash_comparison_scope": "Within these four exports only; hash equality tests identical decoded bytes, not participant identity.",
    }
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8")
    print(f"{report['status']} | {report['total_frames']} images | gaps {[p['device_elapsed_from_last_a_to_first_b_seconds'] for p in pairs]}")


if __name__ == "__main__":
    main()

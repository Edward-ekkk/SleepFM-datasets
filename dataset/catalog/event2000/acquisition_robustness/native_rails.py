"""Measure sustained ADC rail runs in the original five PSG-IPA respiratory EDFs."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def rail_runs(samples, value, hz):
    mask = samples == value
    edges = np.flatnonzero(np.diff(mask, prepend=False, append=False))
    starts, ends = edges[::2], edges[1::2]
    lengths = ends - starts
    keep = lengths >= hz
    return {
        "rail_samples": int(mask.sum()),
        "runs_at_least_one_second": int(keep.sum()),
        "seconds_in_those_runs": float(lengths[keep].sum() / hz),
        "longest_seconds": float(max(lengths, default=0) / hz),
        "first_sustained_start_seconds": float(starts[keep][0] / hz) if keep.any() else None,
    }


def examine(edf, expected):
    with edf.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != expected:
            raise ValueError(f"Official checksum mismatch for {edf.name}")
        stream.seek(0)
        hdr = stream.read(256)
        offset, records, duration, channels = (int(hdr[184:192]), int(hdr[236:244]),
                                                float(hdr[244:252]), int(hdr[252:256]))
        fields = {}
        for name, width in [("label", 16), ("sensor", 80), ("unit", 8), ("pmin", 8), ("pmax", 8),
                            ("dmin", 8), ("dmax", 8), ("filter", 80), ("samples", 8), ("reserved", 32)]:
            fields[name] = [stream.read(width).decode("latin1").strip() for _ in range(channels)]
        sizes = list(map(int, fields["samples"]))
        if stream.tell() != offset or edf.stat().st_size != offset + records * 2 * sum(sizes):
            raise ValueError(f"EDF geometry mismatch for {edf.name}")
    block = np.memmap(edf, dtype="<i2", mode="r", offset=offset, shape=(records, sum(sizes)))
    observations = {}
    for name in ["Resp nasal", "Resp chest", "Resp abdomen"]:
        i = fields["label"].index(name)
        begin, size = sum(sizes[:i]), sizes[i]
        hz = size / duration
        signal = block[:, begin:begin + size].ravel()
        ends = list(map(int, (fields["dmin"][i], fields["dmax"][i])))
        observations[name] = {"Hz": hz, "edf_digital_range": ends,
                              "low": rail_runs(signal, ends[0], hz), "high": rail_runs(signal, ends[1], hz)}
    return {"public_record": edf.stem, "official_sha256": digest, "seconds": records * duration,
            "channels": observations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    checksums = {}
    for line in (args.release_root / "SHA256SUMS.txt").read_text().splitlines():
        if line.strip():
            digest, key = line.split(None, 1)
            checksums[key.strip().lstrip("*./")] = digest
    records = []
    for i in range(1, 6):
        key = f"Resp_events/PSG/SN{i}_Respiration.edf"
        records.append(examine(args.release_root / key, checksums[key]))
    report = {"source": "https://physionet.org/content/psg-ipa/1.0.0/", "release": "1.0.0",
              "scope": "Full night, native digital samples, three respiration channels. A sustained run is >=1 s at one EDF endpoint. This is an acquisition condition descriptor, not a change to input QC. Cause and physical disconnection are unknown.",
              "records": records}
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()

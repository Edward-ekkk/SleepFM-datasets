"""Read original ASPEN Figshare v1 WFDB pairs in deposited column order."""

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np


def _header(path):
    lines = [
        s.split()
        for s in path.read_text(encoding="utf-8-sig").splitlines()
        if s.strip() and not s.lstrip().startswith("#")
    ]
    name, channels, frequency, frames = lines[0][:4]
    if channels != "7" or frequency != "100" or len(lines) != 8:
        raise ValueError("Unexpected ASPEN header layout")
    fields = []
    for signal in lines[1:]:
        if signal[:2] != [name + ".dat", "16"]:
            raise ValueError("Unsupported signal file or WFDB format")
        m = re.fullmatch(r"([0-9.+eE-]+)\((-?\d+)\)/(.+)", signal[2])
        if not m or float(m[1]) <= 0:
            raise ValueError("Missing or invalid WFDB calibration")
        fields.append(
            dict(
                gain=float(m[1]),
                baseline=int(m[2]),
                unit=m[3],
                initial=int(signal[5]),
                checksum=int(signal[6]),
            )
        )
    return name, int(frames), fields


def audit_pair(directory, record, manifest=None):
    """Check original bytes and WFDB first samples, lengths and per-channel checksums."""
    if record not in {f"G-ID00{i}" for i in range(1, 8)}:
        raise ValueError("Unknown deposited record name")
    header = directory / (record + ".hea")
    signal = directory / (record + ".dat")
    if manifest is None:
        manifest = json.loads(Path(__file__).with_name("ORIGINALS.json").read_bytes())
    digests = {f["name"]: f["sha256"] for f in manifest["files"]}
    if hashlib.sha256(header.read_bytes()).hexdigest() != digests[header.name]:
        raise ValueError("Header differs from Figshare v1")
    name, expected_frames, fields = _header(header)
    with signal.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != digests[signal.name]:
        raise ValueError("Signal differs from Figshare v1")
    if signal.stat().st_size % 14:
        raise ValueError("Incomplete seven-channel frame")
    data = np.memmap(signal, dtype="<i2", mode="r").reshape(-1, 7)
    sums = (data.sum(axis=0, dtype=np.int64) % 65536).astype(np.uint16).view(np.int16)
    initial_ok = int(np.count_nonzero(data[0] == [s["initial"] for s in fields]))
    checksum_ok = int(np.count_nonzero(sums == [s["checksum"] for s in fields]))
    return dict(
        record=record,
        header_internal_name=name,
        header_frames=expected_frames,
        actual_frames=len(data),
        sampling_hz=100,
        initial_columns_matched=initial_ok,
        checksum_columns_matched=checksum_ok,
        sha256=digest,
        pair_valid=bool(
            len(data) == expected_frames and initial_ok == checksum_ok == 7
        ),
    )


def read_span(directory, record, start_frame, stop_frame):
    """Return calibrated values and their units. Both frame indices use the published 100 Hz clock."""
    directory = Path(directory)
    check = audit_pair(directory, record)
    if not check["pair_valid"]:
        raise ValueError(f"{record} has a mismatched published header/signal pair")
    if not (
        isinstance(start_frame, int)
        and isinstance(stop_frame, int)
        and 0 <= start_frame < stop_frame <= check["actual_frames"]
    ):
        raise ValueError("Invalid half-open frame range")
    _, _, fields = _header(directory / (record + ".hea"))
    data = np.memmap(
        directory / (record + ".dat"),
        mode="r",
        dtype="<i2",
        offset=start_frame * 14,
        shape=(stop_frame - start_frame, 7),
    )
    values = (data.astype(float) - [s["baseline"] for s in fields]) / [
        s["gain"] for s in fields
    ]
    values[data == -32768] = np.nan
    return values, [s["unit"] for s in fields]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", type=Path, help="Directory containing the original .hea and .dat"
    )
    parser.add_argument("record", help="Deposited filename without extension")
    args = parser.parse_args()
    print(json.dumps(audit_pair(args.directory, args.record), indent=2))

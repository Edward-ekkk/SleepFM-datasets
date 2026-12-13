"""Read only the source-native AIRFLOW values while hashing all original bytes."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import time

import numpy as np
import requests


def original_chunks(url, size):
    """Retry a bounded byte range without replaying samples already emitted."""
    step = 4 * 1024 * 1024
    for start in range(0, size, step):
        stop = min(size, start + step) - 1
        for attempt in range(3):
            full_response = False
            try:
                with requests.get(
                    url,
                    headers={
                        "Range": f"bytes={start}-{stop}",
                        "Accept-Encoding": "identity",
                    },
                    stream=True,
                    timeout=(10, 40),
                ) as response:
                    response.raise_for_status()
                    if response.status_code == 200 and start == 0:
                        full_response = True
                        # Some mirrors ignore Range and return the whole original.
                        yield from response.iter_content(1024 * 1024)
                        return
                    expected_range = f"bytes {start}-{stop}/{size}"
                    if (
                        response.status_code != 206
                        or response.headers.get("Content-Range") != expected_range
                    ):
                        raise requests.RequestException(
                            "Mirror returned an unexpected range"
                        )
                    payload = response.content
                    if len(payload) != stop - start + 1:
                        raise requests.RequestException("Incomplete byte range")
                break
            except requests.RequestException:
                if attempt == 2 or full_response:
                    raise
                time.sleep(1 + attempt)
        yield payload


def inspect(base, header, expected):
    signal_header = header.splitlines()[0].split()
    rid = signal_header[0]
    nchan, rate, n = int(signal_header[1]), int(signal_header[2]), int(signal_header[3])
    names = [
        l.split()[-1]
        for l in header.splitlines()[1:]
        if l.strip() and not l.startswith("#")
    ]
    if (
        len(names) != nchan
        or names.count("AIRFLOW") != 1
        or not all(
            l.split()[1] == "16+24"
            for l in header.splitlines()[1:]
            if l.strip() and not l.startswith("#")
        )
    ):
        raise ValueError("Unsupported WFDB layout")
    step = nchan * 2
    column = names.index("AIRFLOW")
    original = hashlib.sha256()
    count = nonzero = size = 0
    small = large = None
    rest = b""
    offset = 24
    url = base + f"training/{rid}/{rid}.mat"
    for chunk in original_chunks(url, offset + n * step):
        original.update(chunk)
        size += len(chunk)
        data = rest + chunk
        if offset:
            if len(data) < offset:
                rest = data
                continue
            # The first 24 bytes are the MATLAB v4 matrix prologue.
            kind, rows, cols, imag, namelen = struct.unpack("<5i", data[:20])
            if (kind, rows, cols, imag, namelen, data[20:24]) != (
                30,
                nchan,
                n,
                0,
                4,
                b"val\0",
            ):
                raise ValueError("Unexpected MATLAB matrix prologue")
            data = data[offset:]
            offset = 0
        end = len(data) // step * step
        rest = data[end:]
        if not end:
            continue
        flow = np.frombuffer(data[:end], dtype="<i2").reshape(-1, nchan)[:, column]
        count += len(flow)
        nonzero += int(np.count_nonzero(flow))
        small = int(flow.min()) if small is None else min(small, int(flow.min()))
        large = int(flow.max()) if large is None else max(large, int(flow.max()))
    if rest or count != n or original.hexdigest() != expected:
        raise ValueError("Signal length or official SHA-256 mismatch")
    return dict(
        id=rid,
        source_url=url,
        sha256=expected,
        bytes=size,
        sampling_rate_hz=rate,
        samples=count,
        nonzero_airflow_samples=nonzero,
        min_airflow_digital=small,
        max_airflow_digital=large,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "official_header", type=Path, help="The official tr07-0709.hea file"
    )
    parser.add_argument("official_sha256sums", type=Path)
    args = parser.parse_args()
    head = args.official_header.read_bytes()
    sums = {
        p: h
        for line in args.official_sha256sums.read_text().splitlines()
        for h, p in [line.split(None, 1)]
    }
    root = "training/tr07-0709/tr07-0709"
    if hashlib.sha256(head).hexdigest() != sums[root + ".hea"]:
        raise ValueError("Header checksum mismatch")
    for base in (
        "https://physionet-open.s3.amazonaws.com/challenge-2018/1.0.0/",
        "https://physionet.org/files/challenge-2018/1.0.0/",
        "https://www.physionet.org/files/challenge-2018/1.0.0/",
    ):
        try:
            result = inspect(base, head.decode(), sums[root + ".mat"])
            result.update(header_sha256=sums[root + ".hea"])
            print(json.dumps(result, indent=2))
            break
        except requests.RequestException as e:
            print(type(e).__name__, base, file=sys.stderr, flush=True)
    else:
        raise SystemExit("No complete source response")

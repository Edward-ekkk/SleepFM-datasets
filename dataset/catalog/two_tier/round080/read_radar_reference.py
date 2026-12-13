"""Read the first, complete PSG reference structure of an original Radar Sleep Dataset MAT."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
import requests
from scipy.io import loadmat

MAX_BLOCK = 16 * 1024 * 1024


def collect(source):
    def read(n):
        if source.startswith("https://"):
            with requests.get(source, headers={"Range": f"bytes=0-{n-1}", "Accept-Encoding": "identity"},
                              stream=True, timeout=(15, 60)) as r:
                r.raise_for_status()
                if r.status_code == 206 and not r.headers.get("Content-Range","").startswith("bytes 0-"):
                    raise ValueError("Server returned another part of the file")
                return r.raw.read(n)
        with Path(source).open("rb") as fd:
            return fd.read(n)
    prefix = read(1024*1024)
    if not prefix.startswith(b"MATLAB 5.0 MAT-file") or prefix[126:128] != b"IM":
        raise ValueError("Expected a little-endian MATLAB v5 file")
    tag, block_bytes = struct.unpack_from("<II",prefix,128)
    end = 136 + block_bytes
    if tag != 15 or not 136 < end <= MAX_BLOCK:
        raise ValueError("Expected compressed PSG reference as the first MAT variable")
    if end > len(prefix):
        prefix = read(end)
    if len(prefix) < end:
        raise ValueError("Incomplete compressed MAT variable")
    return prefix[:end]


def read_reference(source):
    """Return the author's arrays, alongside the exact bytes of the first MAT variable and file header."""
    block = collect(source)
    a = loadmat(BytesIO(block), struct_as_record=False, squeeze_me=True)["Alice_Array"]
    channels = {key:np.atleast_1d(getattr(a,key)) for key in a._fieldnames}
    return channels, block


def describe(source):
    channels, block = read_reference(source)
    times = channels["Time_Compensated"].reshape(-1)
    labels = channels["EventsN"].reshape(-1)
    same_length = [k for k,v in channels.items() if v.size==times.size]
    if "ABD" not in same_length or len(labels)!=len(times):
        raise ValueError("Abdominal belt, labels and time do not share an axis")
    step = np.diff(times)*86400  # MATLAB serial days
    if not len(step) or not np.isfinite(step).all():
        raise ValueError("Compensated time is missing or nonfinite")
    values, counts = np.unique(labels,return_counts=True)
    if not set(values).issubset({0,1,2}):
        raise ValueError("Unexpected author label")
    return dict(first_complete_variable_bytes=len(block),first_variable_with_header_sha256=sha256(block).hexdigest(),
                reference_fields=list(channels),fields_with_sample_axis=same_length,samples=len(times),
                duration_between_endpoints_hours=float((times[-1]-times[0])*24),
                median_step_seconds=float(np.median(step)),nonpositive_time_steps=int(np.sum(step<=0)),
                simplified_label_sample_counts={str(int(v)):int(c) for v,c in zip(values,counts)},
                event_name_storage=str(channels["Events_name"].dtype))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",help="Local original MAT path or public HTTPS file URL")
    args=parser.parse_args()
    print(json.dumps(describe(args.source),ensure_ascii=False,indent=2))

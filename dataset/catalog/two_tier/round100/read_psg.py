"""Read the published EDF/XML pairs in Zenodo 7822289 into *provisional* TimeBase inputs.

This does not infer patient age, treatment, the scorer, or a global EDF/XML
clock correction. It does not admit records or change frozen model inputs.
Run under the project environment (numpy, scipy, h5py and libarchive-c).
"""
import argparse
from collections import Counter
from decimal import ROUND_CEILING
from hashlib import md5, sha256
import json
from pathlib import Path
import sys

import libarchive
import numpy as np
from inspect_psg import HERE, TYPES, header, parse_edf, read_scores, require, samples

sys.path.insert(0, str(HERE.parents[2]))
from experiment_ready.common import strict_starts, make_targets
from experiment_ready.remaining_v1.build_sources import resample
from experiment_ready.additional_v1.build_sources import normalization


def check_archive(path, spec):
    h = md5()
    with path.open("rb") as f:
        for buf in iter(lambda: f.read(4194304), b""):
            h.update(buf)
    require(path.stat().st_size == spec["size"] and "md5:"+h.hexdigest() == spec["checksum"],
            "Publisher checksum mismatch")


def chunks(f, member, prefix, ending):
    require(not member["solid"], "This release uses independent members")
    f.seek(member["offset"])
    size = member["bytes"] + member["stored"]
    data = f.read(size)
    require(len(data) == size, "Incomplete member")
    kind, n, stored, _ = header(data)
    require(kind == 2 and (n, stored) == (member["bytes"], member["stored"]), "Header mismatch")
    with libarchive.memory_reader(prefix+data+ending, format_name="rar5") as stream:
        item = next(iter(stream))
        require(item.size == member["raw"], "File length mismatch")
        total = 0
        for chunk in item.get_blocks(1024*1024):
            total += len(chunk)
            yield chunk
        require(total == member["raw"], "Incomplete decompression")


def read_native(f, member, prefix, ending, reference):
    return decode_native(chunks(f, member, prefix, ending), member, reference)


def decode_native(blocks, member, reference):
    """Parse a verified archive member from a streaming decoder."""
    first = next(blocks)
    hdr = parse_edf(first, member["raw"])
    h = hdr["header_bytes"]
    require(hdr["seconds"] == reference["seconds"] and hdr["channels"] == reference["channels"],
            "EDF header differs from index")
    require(sha256(first[h:h+64000]).hexdigest() == reference["signal_prefix_sha256"], "EDF mismatch")
    width = hdr["values_per_second"]
    n = hdr["seconds"]
    # Only retain the respiratory, oximetry and quality channels.
    native = {key: np.empty((n, spec["hz"]), dtype="<i2") for key, spec in hdr["channels"].items()}
    pending = first[h:]
    used = 0
    digest = sha256()
    while True:
        count = len(pending)//(2*width)
        raw = pending[:count*2*width]
        digest.update(raw)
        matrix = np.frombuffer(raw, dtype="<i2").reshape(count, width)
        for key, target in native.items():
            ch = hdr["channels"][key]
            a = ch["offset"]
            target[used:used+count] = matrix[:, a:a+ch["hz"]]
        used += count
        pending = pending[len(raw):]
        block = next(blocks, None)
        if block is None:
            break
        pending += block
    require(not pending and used == n, "Incomplete EDF signal")
    return hdr, native, digest.hexdigest()


def resampled_view(hdr, native, flow):
    n = hdr["seconds"]
    values, valid, qc = [], [], {}
    for key in (flow, "SpO2", "Thor", "Abdo"):
        ch = hdr["channels"][key]
        digital = native[key].reshape(-1)
        physical = samples(digital, ch)
        lo, hi = ch["digital"]
        good = (physical > 0) & (physical <= 100) if key == "SpO2" else (digital != lo) & (digital != hi)
        good &= np.isfinite(physical)
        y, mask, _ = resample(physical, good, ch["hz"], n*32, oxygen=key == "SpO2")
        values.append(y)
        valid.append(mask)
        qc[key] = dict(invalid_native=int((~good).sum()), different_values=int(np.unique(digital).size),
                       native_sha256=sha256(digital.astype("<i2", copy=False).tobytes()).hexdigest(),
                       descending_calibration=ch["physical"][1] < ch["physical"][0])
    return np.stack(values), np.stack(valid), qc


def make_view(hdr, native, flow):
    arr, ok, qc = resampled_view(hdr, native, flow)
    y, joint, _ = normalization(arr, ok)
    starts, _ = strict_starts(joint, y)
    constant = []
    for j in range(4):
        retained = y[j, 900*32:-900*32]
        if not np.any(np.isfinite(retained)) or np.nanstd(retained, dtype=np.float64) < 1e-12:
            constant.append(j)
    return y, starts, qc, constant


def raster(events, n):
    positive = np.zeros(n*32, dtype=np.uint8)
    artifact = np.zeros(n*32, dtype=bool)
    for label, t0, t1, _ in events:
        # Native half-open continuous intervals on the provisional zero-offset axis.
        left = max(0, int((t0*32).to_integral_value(rounding=ROUND_CEILING)))
        right = min(n*32, int((t1*32).to_integral_value(rounding=ROUND_CEILING)))
        if right > left:
            if label in TYPES:
                positive[left:right] = 1
            elif label == "SpO2 artifact":
                artifact[left:right] = True
    return positive, artifact


def read_pair(f, spec, index, reference, prefix, ending):
    """Yield (summary, float32[4,time], starts_s, provisional_targets) per flow choice.

    For start s, y[:,32*s:32*(s+80)] uses [flow, oxygen, thorax, abdomen].
    Labels assume exhaustive respiratory scoring and no offset. This assumption
    is explicitly unverified. No window should be passed to a training loader.
    """
    edf, xml = spec["index"]["members"][2*index:2*index+2]
    require(xml["format"] == ".xml" and edf["format"] in ("none", ".edf"), "Pair mismatch")
    x = b"".join(chunks(f, xml, prefix, ending))
    require(sha256(x).hexdigest() == reference["xml_sha256"], "Annotation mismatch")
    stages, events = read_scores(x)
    hdr, raw, sha = read_native(f, edf, prefix, ending, reference)
    yield from views_from_native(hdr, raw, sha, events, reference)


def views_from_native(hdr, raw, sha, events, reference):
    """Apply identical channel, QC and provisional target logic to either decoder."""
    n = hdr["seconds"]
    positive, artifact = raster(events, n)
    status = next(k for k in ("Ox Status", "OxStatus") if k in raw)
    possible = len(range(900, n-900-80+1, 10))
    for choice in ("primary_flow", "alternative_flow"):
        flow = reference[choice]
        y, starts, qc, constants = make_view(hdr, raw, flow)
        # The oxygen artifact labels are shown separately, never used for
        # normalization, redefining the frozen QC threshold, or finding a lag.
        cs = np.r_[0, np.cumsum(artifact)]
        clean = cs[(starts+80)*32] == cs[starts*32]
        target = make_targets(starts, positive, np.ones(n, bool), np.full(n, -1, dtype=np.int8))
        labels = target["respiratory_target"]
        summary = dict(key=reference["key"], flow=flow, choice=choice, signal_data_sha256=sha,
                       duration_seconds=n, candidate_windows=possible, signal_windows=len(starts),
                       provisional_positive=int((labels == 1).sum()), provisional_negative=int((labels == 0).sum()),
                       provisional_target_seconds=10*len(starts), coverage=len(starts)/possible,
                       artifact_overlapping_windows=int((~clean).sum()), minus_oxygen_artifact_windows=int(clean.sum()),
                       status_histogram=dict(Counter(map(int, raw[status].reshape(-1)))),
                       flat_roles=constants, qc=qc, strictly_admitted=False)
        yield summary, y, starts, labels


def run(folder):
    specs = json.loads((HERE/"ranges.json").read_text(encoding="utf8"))
    info = json.loads((HERE/"paired.json").read_text(encoding="utf8"))
    for spec, group in zip(specs, info["sources"], strict=True):
        path = folder/spec["name"]
        check_archive(path, spec)
        with path.open("rb") as f:
            prefix = f.read(spec["index"]["first_offset"])
            f.seek(-8, 2)
            ending = f.read()
            for index, ref in enumerate(group["records"]):
                for stats, _, _, _ in read_pair(f, spec, index, ref, prefix, ending):
                    yield stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("archive_folder", type=Path)
    options = ap.parse_args()
    for record in run(options.archive_folder):
        print(json.dumps(record, allow_nan=False), flush=True)

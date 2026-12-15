"""Verify partial byte ranges of Zenodo 7822289 without extracting subject files.

Python 3.10+, numpy, libarchive-c with RAR5 support. Read local original archives
or use --remote for the published short ranges only. No EDF names, identifying
header fields, absolute timestamps or original waveforms are printed or saved.
"""
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree
import zlib

import libarchive
import numpy as np

HERE = Path(__file__).resolve().parent
TYPES = {"Central Apnea", "Mixed Apnea", "Obstructive Apnea", "Hypopnea"}
THERMAL = ("Termistor", "Thermistor")
ROLES = ("Nasal Pressure", "NASAL KANUL", "Airflow", *THERMAL, "SpO2", "Thor", "Abdo", "Ox Status", "OxStatus")


def require(value, message):
    if not value:
        raise ValueError(message)


def load_ranges(spec, source=None, getter=None):
    chunks = {}
    target = source / spec["name"] if source else None
    if target:
        require(target.stat().st_size == spec["size"], "Wrong archive length")
    for span in spec["ranges"]:
        a, b = span["start"], span["end"]
        n = b - a + 1
        if getter:
            data = getter(a, b)
        elif target:
            with target.open("rb") as f:
                f.seek(a)
                data = f.read(n)
        else:
            headers = {"Range": f"bytes={a}-{b}", "Accept-Encoding": "identity"}
            with urlopen(Request(spec["url"], headers=headers), timeout=90) as response:
                require(response.status == 206 and response.headers["Content-Range"] ==
                        f"bytes {a}-{b}/{spec['size']}", "Partial response required")
                data = response.read(n + 1)
        require(len(data) == n and sha256(data).hexdigest() == span["sha256"], "Range integrity failure")
        chunks[a] = data

    def get(start, n):
        for offset, data in chunks.items():
            if offset <= start and start + n <= offset + len(data):
                return data[start-offset:start-offset+n]
        raise ValueError("Outside the verified ranges")
    return get


def number(raw, offset):
    value = 0
    for i in range(10):
        octet = raw[offset+i]
        value |= (octet & 127) << (7*i)
        if not octet & 128:
            return value, offset+i+1
    raise ValueError("Invalid RAR integer")


def header(raw):
    n, start = number(raw, 4)
    end = start + n
    require(len(raw) >= end and zlib.crc32(raw[4:end]) == int.from_bytes(raw[:4], "little"), "Header CRC")
    kind, p = number(raw, start)
    flags, p = number(raw, p)
    if flags & 1:
        _, p = number(raw, p)
    stored, p = number(raw, p) if flags & 2 else (0, p)
    attr, p = number(raw, p)
    return kind, end, stored, attr


def entries(spec, get):
    directory = spec["index"]
    cursor = directory["first_offset"]
    prefix = get(0, cursor)
    close = get(spec["size"] - 8, 8)
    require(prefix[:8] == b"Rar!\x1a\x07\x01\x00" and header(prefix[8:])[0] == 1, "Wrong container")
    require(header(close)[0] == 5, "Missing end marker")
    for j, row in enumerate(directory["members"]):
        require(row["offset"] == cursor and not row["solid"] and row["type"] == 2, "Unexpected RAR layout")
        xml = row["format"] == ".xml"
        length = row["bytes"] + row["stored"]
        need = length if xml else 1048576 - (cursor if j == 0 else 0)
        raw = get(cursor, need)
        kind, size, stored, attr = header(raw)
        require((kind, size, stored) == (2, row["bytes"], row["stored"]) and not attr & 1, "Header mismatch")
        # Independent RAR members. Reuse the archive's real end block so the XML
        # decoder can finish the last compressed block and verify the member CRC.
        with libarchive.memory_reader(prefix + raw + close, format_name="rar5") as archive:
            entry = next(iter(archive))
            require(entry.size == row["raw"], "Uncompressed size mismatch")
            folder = entry.pathname.replace("\\", "/").rsplit("/", 1)[0]
            if xml:
                value = b"".join(entry.get_blocks())
                require(len(value) == entry.size, "Partial XML")
            else:
                value = next(entry.get_blocks(131072))
            yield folder, xml, row["raw"], value
        cursor += length
    quick = directory["quick"]
    while cursor < quick:
        kind, length, stored, attr = header(get(cursor, quick-cursor))
        require(kind == 2 and stored == 0 and attr & 1, "Unexpected member after last pair")
        cursor += length
    require(cursor == quick and header(get(quick, spec["size"]-quick))[0] == 3, "Missing service index")


def parse_edf(b, size):
    require(b[:8].strip() == b"0" and not b[192:236].strip().startswith(b"EDF+D"), "Expected continuous EDF")
    n = int(b[252:256])
    h = int(b[184:192])
    seconds = int(b[236:244])
    require(h == (n+1)*256 and float(b[244:252]) == 1 and 1 <= n <= 256, "EDF record structure")

    def field(offset, width, j):
        pos = 256 + n*offset + width*j
        return b[pos:pos+width].decode("latin1").strip()
    labels = [field(0, 16, j) for j in range(n)]
    hz = [int(field(216, 8, j)) for j in range(n)]
    require(size == h+2*sum(hz)*seconds and min(hz) > 0, "Unexpected EDF size")
    channels = {}
    offset = 0
    for j, name in enumerate(labels):
        if name in ROLES:
            require(name not in channels, "Ambiguous channel")
            lo, hi, dmin, dmax = [float(field(k, 8, j)) for k in (104, 112, 120, 128)]
            require(dmin < dmax and lo != hi, "Degenerate EDF calibration")
            channels[name] = dict(hz=hz[j], offset=offset, unit=field(96, 8, j),
                                  physical=[lo, hi], digital=[dmin, dmax])
        offset += hz[j]
    return dict(seconds=seconds, header_bytes=h, values_per_second=offset, n_channels=n, channels=channels)


def samples(digital, ch):
    """Map EDF digital values without reversing the sign of descending calibrations."""
    lo, hi = ch["physical"]
    a, b = ch["digital"]
    return (digital.astype(np.float64)-a)*((hi-lo)/(b-a))+lo


def read_scores(data):
    root = ElementTree.fromstring(data)
    require(root.tag == "CMPStudyConfig" and int(root.findtext("EpochLength")) == 30, "Scoring schema")
    stages = [int(x.text) for x in root.findall(".//SleepStage")]
    events = []
    for event in root.findall(".//ScoredEvent"):
        label = event.findtext("Name")
        if label not in TYPES and label != "SpO2 artifact":
            continue
        start = Decimal(event.findtext("Start"))
        dur = Decimal(event.findtext("Duration"))
        require(start.is_finite() and dur.is_finite() and dur > 0, "Invalid interval")
        events.append((label, start, start+dur, event.findtext("Input")))
    return stages, events


def audit(spec, get):
    prefix_ids = set()
    signal = {}
    records = []
    for folder, xml, size, content in entries(spec, get):
        if not xml:
            require(folder not in signal, "Multiple EDF files for a folder")
            signal[folder] = (parse_edf(content, size), content)
            continue
        require(folder in signal, "Unpaired XML")
        hdr, b = signal[folder]
        require(b is not None, "Duplicate XML")
        signal[folder] = (hdr, None)
        n = hdr["seconds"]
        code = spec["role"][0] + f"{len(records)+1:02d}"
        channels = hdr["channels"]
        nasal = "Nasal Pressure" if "Nasal Pressure" in channels else "NASAL KANUL"
        second = next(k for k in (*THERMAL, "Airflow") if k in channels)
        require({nasal, "SpO2", "Thor", "Abdo", second} <= set(channels), "Missing channel")
        h = hdr["header_bytes"]
        width = hdr["values_per_second"]
        require(len(b) >= h+64000, "Short decoded prefix")
        digital = np.frombuffer(b[h:h+2*width*3], dtype="<i2").reshape(3, width)
        observed = {}
        for name in [nasal, "SpO2", "Thor", "Abdo", second]:
            channel = channels[name]
            left = channel["offset"]
            sample = digital[:, left:left+channel["hz"]]
            require(np.isfinite(samples(sample, channel)).all(), "Nonfinite prefix")
            observed[name] = int(np.unique(sample).size)
        stages, events = read_scores(content)
        counts = Counter()
        inputs = Counter()
        overruns = []
        for label, start, end, name in events:
            if label not in TYPES:
                continue
            counts[label] += 1
            inputs[name] += 1
            if start < 0 or end > n:
                overruns.append(dict(label=label, start_s=str(start), end_s=str(end),
                                     outside_right_s=str(max(end-n, 0)),
                                     intersects_retained_span=bool(start < n-900 and end > 900)))
        key = sha256(b[h:h+64000]).hexdigest()
        prefix_ids.add(key)
        groups = folder.rsplit("/", 1)[0]
        records.append(dict(key=code, seconds=n, channels=channels,
                            primary_flow=nasal, alternative_flow=second,
                            different_digital_values_first_3s=observed,
                            xml_sha256=sha256(content).hexdigest(), signal_prefix_sha256=key,
                            epoch_count=len(stages), stage_seconds_minus_signal=len(stages)*30-n,
                            apnea_hypopnea=dict(counts), scorer_input=dict(inputs), outside=overruns,
                            oxygen_artifact_rows=sum(v[0] == "SpO2 artifact" for v in events),
                            group=groups))
    require(all(b is None for _, b in signal.values()), "Missing annotation")
    bins = Counter(r.pop("group") for r in records)
    return dict(pairs=len(records), folder_group_counts=sorted(bins.values()),
                unique_signal_prefixes=len(prefix_ids), records=records)


def summarize(data):
    records = [r for group in data for r in group["records"]]
    counts = sum((Counter(r["apnea_hypopnea"]) for r in records), Counter())
    return dict(total_pairs=len(records), unique_prefixes=len({r["signal_prefix_sha256"] for r in records}),
                unique_xml=len({r["xml_sha256"] for r in records}), total_signal_seconds=sum(r["seconds"] for r in records),
                events=dict(counts), event_rows=sum(counts.values()),
                input_labels=dict(sum((Counter(r["scorer_input"]) for r in records), Counter())),
                outside_rows=sum(len(r["outside"]) for r in records),
                explicitly_thermal=sum(r["alternative_flow"] in THERMAL for r in records),
                oxygen_artifact_rows=sum(r["oxygen_artifact_rows"] for r in records),
                sources=data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--remote", action="store_true")
    source.add_argument("--archives", type=Path)
    opt = parser.parse_args()
    specs = json.loads((HERE / "ranges.json").read_text(encoding="utf8"))
    result = summarize([audit(s, load_ranges(s, opt.archives)) for s in specs])
    print(json.dumps(result, indent=2))

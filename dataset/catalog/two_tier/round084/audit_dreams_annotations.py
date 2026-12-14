"""Count expert events and stage durations without exporting source annotations or waveforms."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import libarchive
import requests


URL = "https://zenodo.org/records/2650142/files/DatabaseApnea.rar"
SIZE = 753410643
QC_HASH = "ae552520904fd29a4a15d0e08b658a4214204baa7576039f89ea08d5842a17c0"
SECTIONS = {"[vis_" + s + "/PSG]" for s in
            ("obstructive_apnea", "mixed_apnea", "central_apnea", "hypopnea")}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_range(start, end):
    headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
    for suffix in ("?download=1", "", f"?download=1&offset={start}"):
        try:
            with requests.get(URL + suffix, headers=headers, stream=True, timeout=(15, 45)) as response:
                if response.status_code != 206 or response.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}":
                    continue
                chunk = response.content
                if len(chunk) == end - start + 1:
                    return chunk
        except requests.RequestException:
            continue
    raise OSError("Archive range unavailable")


def read_annotations(archive):
    """Use the original RAR4 text members. Validate each against the complete archive inventory."""
    if archive:
        reader = libarchive.file_reader(str(archive))
    else:
        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(read_range, 0, 131071)
            last = pool.submit(read_range, SIZE - 65536, SIZE - 1)
            head, tail = first.result(), last.result()
        # RAR4 uses a 32-byte file header before each short member name.
        # Present the original text member blocks to libarchive, omitting the intervening EDFs.
        boundary = head.index(b"excerpt1.edf") - 32
        resume = tail.index(b"Hypnogram_excerpt1.txt") - 32
        require(head[:7] == b"Rar!\x1a\x07\x00" and head[boundary+2] == tail[resume+2] == 0x74,
                "Unexpected RAR layout")
        text_blocks = head[:boundary] + tail[resume:]
        reader = libarchive.memory_reader(text_blocks)
    files = {}
    with reader as entries:
        for entry in entries:
            if entry.pathname.startswith(("Visual_scoring1_", "Hypnogram_")):
                require(entry.pathname not in files, "Repeated annotation name")
                files[entry.pathname] = b"".join(entry.get_blocks())
    require(len(files) == 24, "Missing annotation members")
    return files


def verified_lines(data, expected):
    require(sha256(data).hexdigest() == expected, "Annotation SHA-256 mismatch")
    return [s.strip() for s in data.decode("utf-8-sig").splitlines() if s.strip()]


def inspect(record, files):
    key = record["record_id"]
    duration = int(record["duration_seconds"])
    stages = verified_lines(files[f"Hypnogram_{key}.txt"], record["hypnogram_sha256"])
    require(stages[0] == "[Hypnogram]", "Hypnogram header mismatch")
    require(Counter(stages[1:]) == record["hypnogram_value_counts"], "Stage counts differ")
    require(duration % 5 == 0 and len(stages)-1 in (duration//5, duration//5+1), "Clock mismatch")
    # Each observed code covers a 5-second period. Ignore a value at the exact EDF end.
    codes = list(map(int, stages[1:1+duration//5]))
    require(all(-3 <= v <= 5 for v in codes), "Unexpected stage")
    asleep = sum(0 <= v <= 4 for v in codes) * 5
    awake = codes.count(5) * 5
    rows = verified_lines(files[f"Visual_scoring1_{key}.txt"], record["event_file_sha256"])
    events = []
    counts = Counter()
    section = None
    for line in rows:
        if line.startswith("["):
            require(line in SECTIONS, "Unexpected scoring section")
            section = line
            continue
        start, length = map(Decimal, line.split())
        require(section and start >= 0 and length > 0 and start+length <= duration, "Event bounds")
        events.append((start, start+length, section))
        counts[section] += 1
    require(counts == record["annotation_sections"], "Event counts differ")
    starts = range(900, duration-900-80+1, 10)
    first, end = starts[0]+40, starts[-1]+50
    onsets = Counter(codes[int(a//5)] for a, _, _ in events)
    overlap_rows = 0
    previous_end = Decimal(0)
    union_time = Decimal(0)
    for a, b, _ in sorted(events):
        overlap_rows += a < previous_end
        union_time += max(Decimal(0), b-max(a,previous_end))
        previous_end = max(previous_end, b)
    return dict(record_id=key, edf_seconds=duration, stage_sleep_seconds=asleep,
                stage_wake_seconds=awake, movement_or_unknown_seconds=duration-asleep-awake,
                excess_terminal_codes=len(stages)-1-len(codes), expert_rows=len(events),
                exact_repeated_rows=len(events)-len(set(events)), rows_overlapping_earlier_rows=overlap_rows,
                event_union_seconds=float(union_time), events_shorter_than_10s=sum(b-a < 10 for a,b,_ in events),
                onsets_during_sleep=sum(n for c,n in onsets.items() if 0 <= c <= 4),
                onsets_during_wake=onsets[5], onsets_during_other=sum(n for c,n in onsets.items() if c < 0),
                geometric_targets=len(starts), target_seconds_before_qc=len(starts)*10,
                target_seconds_staged_asleep=sum(0 <= v <= 4 for v in codes[first//5:end//5])*5,
                onsets_in_target_span=sum(first <= a < end for a,_,_ in events),
                events_fully_inside_target_span=sum(first <= a and b <= end for a,b,_ in events),
                events_outside_target_span=sum(b <= first or a >= end for a,b,_ in events))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native_qc", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    qc = args.native_qc.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(qc).hexdigest() == QC_HASH, "Unexpected native QC version")
    files = read_annotations(args.archive)
    rows = [inspect(record, files) for record in json.loads(qc)["records"]]
    totals = {k:sum(row[k] for row in rows) for k in rows[0] if k != "record_id"}
    require(totals["geometric_targets"] == 35205 and totals["expert_rows"] == 4058, "Historical mismatch")
    report = dict(source=URL, annotation_files_verified_by_sha256=len(files), native_qc_sha256=QC_HASH,
                  method="Native EDF clock, expert event onsets and durations in seconds, 5 s manual stages clipped at the EDF end. Sleep codes 0–4 including REM, wake 5. The target span is the union of [start+40,start+50) for 80 s contexts at 10 s strides after 900 s margins. No signal quality or unknown-label filtering.",
                  waveform_qc_recomputed=False, admitted_records_added=0, totals=totals, records=rows)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
    print(totals)


if __name__ == "__main__":
    main()

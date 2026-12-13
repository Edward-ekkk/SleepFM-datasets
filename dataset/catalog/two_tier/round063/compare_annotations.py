"""Compare official MGH respiratory boundaries with the v2 EEG-derived table."""

import argparse
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from threading import local
from time import sleep
from zipfile import ZipFile

import numpy as np
import requests
from wfdb.io.annotation import proc_ann_bytes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "round061"))
from inspect_event_sources import load_tables

SOURCE = "https://physionet-open.s3.amazonaws.com/challenge-2018/1.0.0/"
threads = local()
TARGETS = {"resp_hypopnea", "resp_obstructiveapnea", "resp_centralapnea", "resp_mixedapnea"}


def get(name):
    if not hasattr(threads, "http"):
        threads.http = requests.Session()
    for attempt in range(4):
        try:
            r = threads.http.get(SOURCE + name, timeout=(12, 45))
            r.raise_for_status()
            return r.content
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError):
            if attempt == 3:
                raise
            sleep(2 ** attempt)


def decode(blob):
    samples, *_, notes = proc_ann_bytes(np.frombuffer(blob, np.uint8).reshape(-1, 2), None)
    waiting = defaultdict(deque)
    events = Counter()
    issues = Counter()
    for tick, note in zip(samples, notes):
        if note.startswith("(resp_"):
            name = note[1:]
            if waiting[name]:
                issues["overlapping_opens_same_type"] += 1
            waiting[name].append(int(tick))
        elif note.startswith("resp_") and note.endswith(")"):
            name = note[:-1]
            if not waiting[name]:
                issues["unpaired_end"] += 1
            else:
                start = waiting[name].popleft()
                if tick > start:
                    events[name, start, int(tick)] += 1
                else:
                    issues["nonpositive_duration"] += 1
    if any(waiting.values()):
        issues["unpaired_start"] = sum(map(len, waiting.values()))
    return events, issues


def by_type(events):
    counts = Counter()
    for (kind, _, _), n in events.items():
        counts[kind] += n
    return dict(sorted(counts.items()))


def compare(subjects, rows, hashes, official, zip_bytes, reader=get):
    ids = {s["subject_id"].removeprefix("CH2018_") for s in subjects if s["cohort"] == "CH2018"}
    derived = defaultdict(Counter)
    for e in rows:
        if not e["subject_id"].startswith("CH2018_") or e["event_class"] != "respiratory":
            continue
        start = Decimal(e["onset_sec"]) * 200
        end = start + Decimal(e["duration_sec"]) * 200
        if max(abs(t - round(t)) for t in (start,end)) > Decimal("0.00001"):
            raise ValueError("Derived time cannot be represented on the original grid")
        sid = e["subject_id"].removeprefix("CH2018_")
        assert sid in ids and end > start
        derived[sid][e["event_type_raw"], round(start), round(end)] += 1
    refs = {s.split(maxsplit=1)[1]:s.split(maxsplit=1)[0] for s in official.decode().splitlines() if s.strip()}
    expected_ids = {Path(n).stem for n in refs if n.startswith("training/") and n.endswith(".arousal")}
    assert ids == expected_ids and len(ids) == 994
    assert sha256(zip_bytes).hexdigest() == refs["new-arousals.zip"]
    with ZipFile(BytesIO(zip_bytes)) as z:
        assert {n + "-arousal.mat" for n in ids} == set(z.namelist()) and len(z.namelist()) == len(ids)
        identical_mats = sum(sha256(z.read(s+"-arousal.mat")).hexdigest() ==
             refs[f"training/{s}/{s}-arousal.mat"] for s in ids)

    def one(s):
        name = f"training/{s}/{s}.arousal"
        blob = reader(name)
        assert sha256(blob).hexdigest() == refs[name]
        raw, issues = decode(blob)
        other = derived[s]
        return dict(record=s, official_annotation_sha256=refs[name], wfdb_bytes=len(blob),
            raw_events=by_type(raw), derived_events=by_type(other), identical=raw==other,
            source_only=by_type(raw-other), derived_only=by_type(other-raw),
            identical_targets=all(k not in TARGETS for k in by_type((raw-other)+(other-raw))),
            marker_issues=dict(issues))

    with ThreadPoolExecutor(max_workers=6) as pool:
        records = list(pool.map(one, sorted(ids)))
    return dict(official_source="https://physionet.org/content/challenge-2018/1.0.0/",
                official_sha256sums_sha256=sha256(official).hexdigest(),
                corrected_archive_sha256=refs["new-arousals.zip"],corrected_archive_bytes=len(zip_bytes),
                corrected_mat_files_equal_official_training_files=identical_mats,
                derived_source="https://doi.org/10.17632/tcsh9j9wgf.2",derived_member_hashes=hashes,
                comparison_grid_hz=200, records=records)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    subjects, rows, _, _, hashes = load_tables()
    result = compare(subjects, rows, hashes, get("SHA256SUMS.txt"), get("new-arousals.zip"))
    args.output.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n", encoding="utf8")

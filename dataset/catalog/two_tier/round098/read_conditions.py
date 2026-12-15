"""Aggregate public Fitbit exports and a published swallowing worksheet.

Usage: python read_conditions.py "SSAQS dataset.zip" ElderlyPhysio-V02.zip EPH-109-1955-s001.xlsx
Python 3.10+ and openpyxl. No extraction, guessing clock offsets or imputing samples.
"""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def rows(archive, name):
    with archive.open(name) as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig", newline=""))


def stamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Offset required")
    return dt


def oxygen(a, path):
    data = defaultdict(list)
    for r in rows(a, path):
        data[stamp(r["timestamp"])].append(float(r["value"]))
    return data


def measure(data):
    totals = Counter()
    previous = None
    run = 0
    for instant, values in sorted(data.items()):
        minute = previous is not None and instant - previous == timedelta(minutes=1)
        if not minute:
            run = 0
        totals["minute_adjacencies"] += int(minute)
        totals["rows"] += len(values)
        totals["duplicate_rows_beyond_first"] += len(values) - 1
        totals["distinct_times"] += 1
        totals["conflicting_times"] += len(set(values)) > 1
        totals["rows_equal_to_50"] += values.count(50)
        if set(values) == {50}:
            run += 1
            totals["times_with_only_50"] += 1
            totals["runs_reaching_5"] += int(run == 5)
        else:
            run = 0
        totals["longest_50_run_in_samples"] = max(run, totals["longest_50_run_in_samples"])
        previous = instant
    return totals


def students(a):
    files = defaultdict(set)
    for path in a.namelist():
        if not path.endswith("/"):
            files[Path(path).parent.as_posix()].add(Path(path).name)
    participants = {k for k, v in files.items() if "daily_questions.csv" in v}
    paired = {k for k in participants if {"oxygen.csv", "sleep.csv"} <= files[k]}
    assert sum("oxygen.csv" in v or "sleep.csv" in v for v in files.values()) == len(paired)
    overall = Counter()
    longest = 0
    unique = set()
    for key in paired:
        data = oxygen(a, key + "/oxygen.csv")
        sample = measure(data)
        # One digest per complete time series, never persist an individual key.
        digest = sha256(repr(sorted(data.items())).encode()).hexdigest()
        unique.add(digest)
        longest = max(longest, sample.pop("longest_50_run_in_samples", 0))
        overall.update(sample)
        overall["exports_with_5_consecutive_50s"] += int(sample["runs_reaching_5"] > 0)
        overall["sleep_summary_rows"] += sum(1 for _ in rows(a, key + "/sleep.csv"))
    return dict(questionnaire_dirs=len(participants), paired_dirs=len(paired),
                distinct_complete_oximetry_exports=len(unique), longest_50_run_in_samples=longest, **overall)


def elderly(a):
    paths = {Path(name).name: name for name in a.namelist() if not name.endswith("/")}
    data = oxygen(a, paths["SPO2.csv"])
    totals = measure(data)
    merged = list(rows(a, paths["Sleep_HR_SpO2_Dataset.csv"]))
    rr = list(rows(a, paths["Respiratory Rate Summary.csv"]))
    stages = list(rows(a, paths["Sleep Stages.csv"]))
    spans = sorted((stamp(r["sleep_stage_start"]), stamp(r["sleep_stage_end"])) for r in stages)
    assert all(s < e for s, e in spans)
    # Half-open union of device annotations, including awake and restless.
    union = []
    for s, e in spans:
        if union and s <= union[-1][1]:
            union[-1][1] = max(union[-1][1], e)
        else:
            union.append([s, e])
    inside = {t: v for t, v in data.items() if any(s <= t < e for s, e in union)}
    overall = json.loads(a.read(paths["Overall Sleep Data.json"]))
    daily = [s for name in a.namelist() if name.endswith("_sleep.json")
             for s in json.loads(a.read(name))["sleep"]]
    ids = {str(r["sleep_id"]) for r in stages}
    summary_ids = {str(x["logId"]) for x in overall}
    daily_ids = {str(x["logId"]) for x in daily}
    links = dict(overall_log_ids=len(summary_ids), daily_log_ids=len(daily_ids),
                 overall_and_daily=len(summary_ids & daily_ids),
                 stage_and_overall=len(ids & summary_ids), stage_and_daily=len(ids & daily_ids))
    return dict(oxygen=totals, stage_rows=len(spans), stage_types=Counter(r["sleep_stage_type"] for r in stages),
                exact_string_id_intersections=links,
                distinct_sleep_ids=len({r["sleep_id"] for r in stages}), stage_union_intervals=len(union),
                distinct_times_in_stage_union=len(inside), distinct_times_outside_stage_union=len(data)-len(inside),
                respiratory_summary_rows=len(rr), joined_table_rows=len(merged),
                joined_table_has_explicit_zone=any(datetime.fromisoformat(r["dateTime"]).tzinfo is not None for r in merged))


def pairs(path):
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(path.read_bytes()), read_only=True, data_only=True)
    trial = list(book["Respiratory phase"].values)[1:]
    nasal = list(book["SNRF - nasal"].values)[1:]
    oro = list(book["SNRF - oronasal"].values)[1:]
    assert len(trial) == len(nasal) == len(oro)
    counts = Counter((n, o) for _, n, o in trial)
    return dict(paired_rows=len(trial), same=sum(v for (x, y), v in counts.items() if x == y),
                blanks=sum(not n or not o for _, n, o in trial),
                counts=[dict(nasal=x, oronasal=y, rows=v) for (x, y), v in counts.items()],
                matching_sheet_positions=sum((c, n) == u[:2] and (c, o) == v[:2]
                                             for (c, n, o), u, v in zip(trial, nasal, oro)),
                separate_retest_rows=len(list(book["Test retest"].values))-1)


if __name__ == "__main__":
    files = list(map(Path, sys.argv[1:]))
    ref = json.loads(Path(__file__).with_name("receipts.json").read_text(encoding="utf-8"))
    for path, key in zip(files, ["341_0", "343_0", "clinical13"], strict=True):
        if sha256(path.read_bytes()).hexdigest() != ref[key]["sha256"]:
            raise ValueError("Unexpected file digest")
    with ZipFile(files[0]) as a, ZipFile(files[1]) as b:
        assert a.testzip() is None and b.testzip() is None
        print(json.dumps(dict(ssaqs=students(a), elderly=elderly(b), swallowing=pairs(files[2])), indent=2))

"""Read 12 checked public files, including four 32 KiB EDF prefixes.

The input directory contains downloaded files named by key in downloads.json.
Full EDFs also work. The recorded SHA-256 for an EDF covers its prefix only.
No binary tool, macro or embedded script from the providers is executed.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
from statistics import median
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import openpyxl
import xlrd


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def edf(data, nbytes):
    require(data[:8].strip() == b"0", "Expected EDF")
    n = int(data[252:256])
    h = int(data[184:192])
    blocks = int(data[236:244])
    length = Decimal(data[244:252].strip().decode())
    require(h == (1+n)*256 and len(data) >= h, "Header length")
    samples = [int(data[256+n*216+8*j:264+n*216+8*j]) for j in range(n)]
    names = [data[256+16*j:272+16*j].decode("latin1").strip() for j in range(n)]
    require(h+blocks*2*sum(samples) == nbytes, "EDF payload length")
    return dict(header=h, signals=n, blocks=blocks, seconds_per_block=float(length),
                total_signal_seconds=int(length*blocks) if length else None,
                channels=[dict(label=name, samples_per_block=k) for name, k in zip(names, samples)])


def annotations(raw):
    """Parse EDF+ TALs, keeping respiratory events and their own relative times."""
    head = edf(raw, len(raw))
    require(head["signals"] == 1 and head["channels"][0]["label"] == "EDF Annotations", "Not annotation-only")
    labels = Counter()
    scored = []
    for tal in raw[head["header"]:].split(b"\x00"):
        if b"\x14" not in tal:
            continue
        stamp, *fields = tal.split(b"\x14")
        for token in fields:
            if not token or token.startswith(b"<"):
                continue
            name = token.split(b"@@")[0].decode("utf8", "replace")
            if name in {"Central apnea", "Mixed apnea", "Obstructive apnea", "Hypopnea"}:
                start, duration = map(Decimal, stamp.decode("ascii").split("\x15"))
                require(duration > 0, "Invalid duration")
                scored.append((name, start, duration))
                labels[name] += 1
            if name == "Desaturation":
                labels[name] += 1
    result = dict(edf=head, counts=labels, respiratory=len(scored), unique_intervals=len(set(scored)),
                  shorter_than_10_seconds=sum(y < 10 for _, _, y in scored),
                  nonmonotonic_start_steps=sum(b[1] < a[1] for a, b in zip(scored, scored[1:])))
    return result, scored


def polyman(data):
    with ZipFile(io.BytesIO(data)) as z:
        files = sorted(n for n in z.namelist() if n.lower().endswith(".edf"))
        require(len(files) == 2, "Unexpected examples")
        return {name: annotations(z.read(name))[0] for name in files}


def mobile(data, index):
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    headings = rows[0]
    groups = {}
    for col, token in enumerate(headings):
        if not re.fullmatch(r"s\d+_(?:HSL|MSL)[12]", token):
            continue
        require(headings[col+1:col+4] == ["Epoch_number", "Start_time", "Sleep_stage"], "Column layout")
        block = [row[col+1:col+4] for row in rows[1:] if row[col+1].strip()]
        def clock(t):
            h, m, s = map(int, t.split(":"))
            return 3600*h+60*m+s
        ts = [clock(r[1]) for r in block]
        groups[token] = dict(epochs=len(block), codes=Counter(r[2] for r in block),
                             epoch_number_errors=sum(int(r[0]) != j for j, r in enumerate(block, 1)),
                             non30s_steps=sum((b-a) % 86400 != 30 for a,b in zip(ts, ts[1:])))
    require(len(groups) == 60 and set(groups) == set(index), "Staging columns vs archive")
    counts = Counter(x.split("_")[0] for x in groups)
    return dict(records=len(groups), subject_prefixes=len(counts),
                all_four_conditions=all({n.split("_")[1] for n in groups if n.startswith(key+"_")} ==
                                        {"HSL1","HSL2","MSL1","MSL2"} for key in counts),
                epochs=sum(x["epochs"] for x in groups.values()),
                codes=sum((x["codes"] for x in groups.values()), Counter()),
                epoch_number_errors=sum(x["epoch_number_errors"] for x in groups.values()),
                non30s_steps=sum(x["non30s_steps"] for x in groups.values()),
                sample_epochs={key:groups[key]["epochs"] for key in ("s00109_HSL1","s00109_MSL1")})


def mask(data1, data2):
    """Use spreadsheet labels, never ordinal columns for cross-device matches."""
    wb = openpyxl.load_workbook(io.BytesIO(data1), read_only=True, data_only=True)
    channels = {}
    for name in ["SpO2 Nonin 1 - smoothed","SpO2 Nonin 2- smoothed","nonin 2 unsmoothed","SpO2 EquiVital"]:
        rows = list(wb[name].values)
        series = {}
        for j, val in enumerate(rows[2]):
            if val != "Time":
                continue
            condition = rows[1][j+1].strip()
            require(condition in {"No mask", "Mask", "Intermittent Mask"}, "Condition")
            require([b[j] for b in rows[3:123]] == list(range(1,121)), "Time index")
            for i in range(j+1, len(rows[2])):
                participant = str(rows[2][i]).strip()
                if not re.fullmatch(r"P[0-9]+", participant):
                    break
                key = (participant, condition)
                require(key not in series, "Column collision")
                series[key] = [r[i] for r in rows[3:123]]
        channels[name] = series
    wb.close()
    def valid(z):
        return isinstance(z, (int, float)) and math.isfinite(z) and 0 < z <= 100
    coverage = {}
    for name, series in channels.items():
        local = {}
        for cond in ("No mask","Mask","Intermittent Mask"):
            tracks = [v for (_, c), v in series.items() if c == cond]
            good = [sum(map(valid, v)) for v in tracks]
            local[cond] = dict(columns=len(tracks), fully_blank=sum(all(x is None for x in t) for t in tracks),
                               partial_validity=sum(0 < n < 120 for n in good), valid=sum(good),
                               blank=sum(z is None for t in tracks for z in t),
                               zeros=sum(z == 0 for t in tracks for z in t),
                               other_invalid=sum(z is not None and not valid(z) for t in tracks for z in t))
        coverage[name] = local
    a = channels["SpO2 Nonin 1 - smoothed"]
    pairs = {}
    for name in ("SpO2 Nonin 2- smoothed", "SpO2 EquiVital"):
        b = channels[name]
        tracks = [[abs(x-y) for x,y in zip(a[k], b[k]) if valid(x) and valid(y)] for k in sorted(a.keys() & b.keys())]
        diff = [d for t in tracks for d in t]
        pairs[name] = dict(matching_columns=len(tracks), with_valid_pairs=sum(bool(t) for t in tracks),
                           comparable_cells=len(diff), median_absolute_points=round(median(diff), 4) if diff else None)
    wb2 = openpyxl.load_workbook(io.BytesIO(data2), read_only=True, data_only=True)
    sheets = [t.title.strip() for t in wb2.worksheets]
    wb2.close()
    return dict(experiment1=coverage, paired_to_nonin1_smoothed=pairs,
                experiment2_sheet_count=len(sheets), experiment2_oximetry_sheets=[t for t in sheets if "nonin" in t.lower()])


def document(b):
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with ZipFile(io.BytesIO(b)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        tables = [[len(t.findall(w+"tr")),len(t.find(w+"tr").findall(w+"tc"))] for t in root.iter(w+"tbl")]
        text = " ".join(t.text or "" for t in root.iter(w+"t")).lower()
        tags = ["epap", "deltaxrs", "piezoelectric", "respiratory rate", "respiration", "sensor", "missing"]
        return dict(table_rows_and_first_row_cells=tables,
                    media_files=sum(k.startswith("word/media/") for k in z.namelist()),
                    mentions=[tag for tag in tags if tag in text])


def run(folder, manifest, index):
    raw = {}
    for code, spec in manifest.items():
        path = folder/code
        if not path.exists():
            path = folder/spec["filename"]
        with path.open("rb") as f:
            b = f.read(spec["read_bytes"]) if spec["status"] == 206 else f.read()
        require(sha256(b).hexdigest() == spec["sha256"], "Digest failure for "+code)
        raw[code] = b
    samples = {k:edf(raw[k], manifest[k]["source_bytes"]) for k in ("mobile_h","mobile_m","yasa_head","ins_head")}
    yasa = list(csv.reader(io.StringIO(raw["yasa_stage"].decode("utf-8-sig"))))
    require(yasa[0] == ["Stage"], "YASA label")
    log = io.StringIO()
    book = xlrd.open_workbook(file_contents=raw["ins_stage"], logfile=log)
    t = book.sheet_by_index(0)
    num = [int(n) for n in t.col_values(1)[2:]]
    require(num == list(range(1, len(num)+1)), "XLS epoch order")
    serial = [float(x) for x in t.col_values(0)[2:]]
    bad_step = sum(abs((b-a)*86400-30) > .01 for a,b in zip(serial,serial[1:]))
    return dict(checked_edf_headers=samples, mobile=mobile(raw["mobile_stage"], index),
                yasa=dict(rows=len(yasa)-1, stage_values=Counter(x[0] for x in yasa[1:])),
                insomnia=dict(epochs=len(num), non30s_steps=bad_step, stages=Counter(t.col_values(2)[2:]),
                              xls_container_warning=bool(log.getvalue().strip())),
                polyman=polyman(raw["poly"]), mask_oxygen=mask(raw["mask1"],raw["mask2"]),
                device_attachments={k:document(raw[k]) for k in ("epap", "mat")})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    parent = Path(__file__).resolve().parent
    def load(key):
        return json.loads((parent/key).read_text(encoding="utf8"))
    print(json.dumps(run(args.folder, load("downloads.json"), load("mobile_index.json")),
                     ensure_ascii=False, indent=2))

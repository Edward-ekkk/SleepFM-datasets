"""Read clinical summary tables for three publications. Report only aggregate values."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from openpyxl import load_workbook
import xlrd


def read_sheet(sheet, key):
    values = iter(sheet.values)
    header = next(values)
    rows = {}
    for cells in values:
        row = dict(zip(header, cells))
        ident = row[key]
        if ident is None or ident in rows:
            raise ValueError(f"Missing or repeated {key} in {sheet.title}")
        rows[ident] = row
    return rows


def is_number(value):
    return type(value) in (int, float) and isfinite(value)


def classes(values):
    counts = [0, 0, 0, 0]
    for value in values:
        if not is_number(value) or value < 0:
            raise ValueError("Expected a nonnegative finite clinical index")
        counts[sum(value >= t for t in (5, 15, 30))] += 1
    return counts


def checked_file(folder, filename):
    source = next(s for s in json.loads((folder/"SOURCE_DOWNLOAD.json").read_bytes())["files"]
                  if s["file"] == filename)
    path = folder/"data"/filename
    if path.stat().st_size != source["bytes"] or sha256(path.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError(f"Source identity mismatch for {path.name}")
    return path


def cameroon(folder):
    sources = ["journal.pone.0227778.s001.xlsx", "journal.pone.0227778.s002.xlsx"]
    tables = []
    for name in sources:
        workbook = load_workbook(checked_file(folder, name), read_only=True, data_only=True)
        try:
            tables.append(read_sheet(workbook.active, "NUMEROFI"))
        finally:
            workbook.close()
    all_people, monitored = tables
    eligible = {i for i,p in all_people.items() if is_number(p["IAH"])}
    if eligible != monitored.keys():
        raise ValueError("Participant membership differs between public tables")
    common = ("AGE", "AO", "AM", "HYPOP", "TOTEVTS", "SPO2MIN", "TPSENREG")
    agrees = {f:sum(all_people[i][f]==v[f] for i,v in monitored.items()) for f in common}
    if not all(n==len(monitored) for n in agrees.values()):
        raise ValueError("Common-field mismatch")
    ai = {i:all_people[i]["IAH"] for i in monitored}
    # Compare the printed index to total events/hour of recording (integer workbook fields).
    comparable = [(v["TOTEVTS"], v["TPSENREG"], ai[i]) for i,v in monitored.items()]
    if not all(all(is_number(s) for s in row) and row[1] > 0 for row in comparable):
        raise ValueError("Unexpected count, duration or index")
    return dict(all_participants=len(all_people), monitored_participants=len(monitored),
                nonnumeric_ahi_in_all_participants=len(all_people)-len(eligible),
                age_range=[min(v["AGE"] for v in monitored.values()),max(v["AGE"] for v in monitored.values())],
                matching_columns=agrees, recording_minutes_range=[min(r[1] for r in comparable), max(r[1] for r in comparable)],
                recording_minutes_below_240=sum(r[1]<240 for r in comparable),
                total_event_cell_matches_four_subtypes=sum(v["TOTEVTS"]==sum(v[k] for k in ("AO","AC","AM","HYPOP")) for v in monitored.values()),
                calculated_index_within_half_event_per_hour=sum(2*abs(n*60-t*a)<=t for n,t,a in comparable),
                class_counts_from_printed_ahi=classes(ai.values()),
                published_participant_flow=dict(enrolled=359,selected=193,recorded=176,valid=111))


def posa(folder):
    p=checked_file(folder,"journal.pone.0250777.s001.xlsx")
    w=load_workbook(p,read_only=True,data_only=True)
    try:
        indices=read_sheet(w["Diagnostic Parameters data"], "ID")
        demog=read_sheet(w["Demographic data"],"ID")
    finally:
        w.close()
    if indices.keys()!=demog.keys():
        raise ValueError("Sheet memberships differ")
    return dict(matched_rows=len(indices),article_analyzed_participants=1218,
                ahi_classes=classes(v["Apnea-hypopnea index (AHI)"] for v in indices.values()),
                odi_classes_descriptive_only=classes(v["Oxygen desaturation index (ODI)"] for v in indices.values()))


def cobra(folder):
    workbook = xlrd.open_workbook(str(checked_file(folder, "journal.pone.0150042.s001.xls")))
    sheet, = [s for s in workbook.sheets() if s.name.strip().lower() == "clincal data"]
    fields={str(v).strip().lower():j for j,v in enumerate(sheet.row_values(0))}
    valid={}
    for field in ("ahi non osa","ahi osa","minimal spo2  osa","minimal spo2  non osa","mean spo2 non osa","mean spo2  osa"):
        values=sheet.col_values(fields[field],start_rowx=1)
        valid[field]=sum(is_number(v) for v in values)
    return dict(numeric_values_by_source_column=valid,individual_event_times_available=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partial_directory",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    summaries={code:reader(args.partial_directory/code) for code,reader in (
        ("YAOUNDE_YCH_OSAHS",cameroon),("POSA_HSAT_ODI",posa),("COBRA_EMBLETTA_ASTHMA",cobra))}
    args.output.write_text(json.dumps(summaries,indent=2)+"\n",encoding="utf8")

"""Reproduce participant-level availability counts from the original publisher files.

Dependencies: openpyxl (XLSX), xlrd (XLS). Run from any directory.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
from zipfile import ZipFile

import openpyxl
import xlrd


PART = Path(__file__).resolve().parents[3] / "partially_compatible"


def read_rows(source, original_name, zipped_member=None):
    folder = PART / source
    metadata = json.loads((folder / "SOURCE_DOWNLOAD.json").read_bytes())
    file = next(x for x in metadata["files"] if x["name"] == original_name)
    payload = (folder / "data" / original_name).read_bytes()
    if sha256(payload).hexdigest() != file["sha256"]:
        raise ValueError(f"Unexpected file hash for {original_name}")
    if zipped_member:
        with ZipFile(BytesIO(payload)) as archive:
            payload = archive.read(zipped_member)
    if (zipped_member or original_name).endswith(".xlsx"):
        book = openpyxl.load_workbook(BytesIO(payload), data_only=True, read_only=True)
        try:
            rows = list(book.active.values)
        finally:
            book.close()
    else:
        book = xlrd.open_workbook(file_contents=payload, on_demand=True)
        try:
            sheet = book.sheet_by_index(0)
            rows = [sheet.row_values(i) for i in range(sheet.nrows)]
        finally:
            book.release_resources()
    return [dict(zip(rows[0], row)) for row in rows[1:]]


def numeric(row, *fields):
    return all(type(row[k]) in (int, float) and isfinite(row[k]) for k in fields)


def summarize():
    stroke = read_rows("CAGLIARI_STROKE_HSAT", "jcm-14-08332-s001.zip", "Dataset S3.xlsx")
    stroke = [row for row in stroke if numeric(row, "IAH", "Age")]
    groups = Counter(sum(row["IAH"] >= bound for bound in (5, 15, 30)) for row in stroke)
    ring = read_rows("BELUN_RING_PSG_PAIRED", "pone.0258040.s001.xls")
    ring = [r for r in ring if numeric(r, "PSG AHI4% (events/h)", "bAHI (events/h)", "PSG TST (min)", "bTST (min)")]
    pm = read_rows("INPATIENT_PORTABLE_PSG_FOLLOWUP", "pone.0168073.s001.xls")
    pm = [r for r in pm if numeric(r, "AHI_PSG", "AHI_PM")]
    oximetry = {}
    for suffix, group in [("s001", "non_COPD"), ("s002", "COPD")]:
        rows = read_rows("VALLADOLID_PORTABLE_OXIMETRY_COPD", f"pone.0188094.{suffix}.xlsx")
        paired = [r for r in rows if numeric(r, "Actual AHI", "Estimated AHI at home", "Estimated AHI in lab")]
        oximetry[group] = dict(paired_rows=len(paired), distinct_IDs_within_sheet=len({r["ID"] for r in paired}))
    return dict(
        CAGLIARI_STROKE_HSAT=dict(rows=len(stroke), distinct_IDs=len({r["ID"] for r in stroke}),
                                 age_range=[min(r["Age"] for r in stroke), max(r["Age"] for r in stroke)],
                                 AHI_classes_5_15_30=[groups[i] for i in range(4)]),
        BELUN_RING_PSG_PAIRED=dict(paired_AHI_TST_rows=len(ring),
                                  different_nonempty_ID_labels=len({r["Patient ID"] for r in ring if r["Patient ID"] not in ("", None)}),
                                  rows_without_ID_label=sum(r["Patient ID"] in ("", None) for r in ring)),
        INPATIENT_PORTABLE_PSG_FOLLOWUP=dict(paired_AHI_rows=len(pm)),
        VALLADOLID_PORTABLE_OXIMETRY_COPD=oximetry,
    )


if __name__ == "__main__":
    print(json.dumps(summarize(), ensure_ascii=False, indent=2))

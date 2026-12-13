"""Read the five apnea and hypopnea codes in the ISRUC authors' annotation dictionary.

The result gives positive evidence at epoch resolution. An empty tuple means
unknown. It is never interpreted as normal breathing or a point event.
"""
import argparse
import json
import re
from pathlib import Path

from openpyxl import load_workbook


CODES = {"OA", "OH", "CA", "CH", "MH"}
SLEEP = {"N1", "N2", "N3", "R", "REM"}


def respiratory_codes(value, *, require_hr=False):
    text = str(value or "").strip().upper()
    # Some source rows put a numeric HR and an event list in a single cell.
    hr = re.match(r"^\d+(?:[.]\d+)?\s+", text)
    if require_hr and not hr:
        return set()
    if hr:
        text = text[hr.end():]
    return {code.strip() for code in text.split(",")} & CODES


def read_epochs(path, *, expected_epochs=None):
    """Return one row per 30-second source epoch in the single scoring table."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    tables = []
    try:
        for sheet in workbook.worksheets:
            # Some exports carry formatting far below the last data row.
            sheet.reset_dimensions()
            epochs = []
            for row in sheet.iter_rows(max_col=5, values_only=True):
                raw_number, stage, _, hr, events = row
                if not re.fullmatch(r"\d+(?:\.0+)?", str(raw_number).strip()):
                    continue
                number = int(float(raw_number))
                if number != len(epochs) + 1 or stage is None:
                    raise ValueError("Invalid or discontinuous source epoch sequence")
                stage = str(stage).strip().upper()
                in_event_cell = respiratory_codes(events)
                in_hr_cell = respiratory_codes(hr, require_hr=True)
                epochs.append(dict(epoch=number, epoch_start_s=(number-1)*30, epoch_end_s=number*30,
                                   stage=stage, codes=tuple(sorted(in_event_cell | in_hr_cell)),
                                   recovered_from_hr_only=bool(in_hr_cell and not in_event_cell)))
            if epochs:
                tables.append(epochs)
    finally:
        workbook.close()
    if len(tables) != 1:
        raise ValueError("Expected exactly one scoring table")
    if expected_epochs is not None and len(tables[0]) != expected_epochs:
        raise ValueError("Scoring duration differs from the native REC header")
    return tables[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--expected-epochs", type=int)
    args = parser.parse_args()
    for item in read_epochs(args.workbook, expected_epochs=args.expected_epochs):
        if item["codes"]:
            print(json.dumps(item))

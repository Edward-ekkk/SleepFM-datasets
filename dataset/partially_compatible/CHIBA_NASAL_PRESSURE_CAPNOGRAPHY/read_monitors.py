"""Read device summaries for the Chiba sedated endoscopy study. Requires openpyxl."""
from pathlib import Path
from openpyxl import load_workbook


def read_monitors(path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    records = {}
    phases = ("Monitor record①　during treatmen", "Monitor record② after treatment")
    try:
        for sheet in phases:
            rows = workbook[sheet].values
            headers = next(rows)
            if headers[:3] != ("Case No", "Device", "Apnea count") or headers[-1] != "False_alarm":
                raise ValueError(f"Unexpected monitor summaries in {sheet}")
            for row in rows:
                key = (sheet, row[0], row[1])
                if key in records or row[0] is None or row[1] not in ("Capnography","Nasal pressure monitor"):
                    raise ValueError("Missing case, duplicate row or unrecognized device")
                records[key] = dict(zip(headers[2:], row[2:]))
        return records
    finally:
        workbook.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    print(len(read_monitors(parser.parse_args().workbook)), "device and procedure-phase rows")

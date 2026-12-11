"""Describe the published Levanger tables without listing participant or session identifiers."""

from pathlib import Path

from openpyxl import load_workbook


def read_rows(path, required_headers):
    """Yield populated rows using the original column names and cached Excel values."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(workbook.active.values)
        headers = next(rows)
        if not set(required_headers).issubset(headers):
            raise ValueError(f"Unexpected columns in {path.name}")
        for row in rows:
            if any(value is not None for value in row):
                yield dict(zip(headers, row))
    finally:
        workbook.close()


if __name__ == "__main__":
    data = Path(__file__).resolve().parent / "data"
    baseline = {row["Patient_ID"] for row in read_rows(data / "pone.0319606.s001.xlsx", ["Patient_ID", "Pre_AHI"])}
    followup = {row["Patient_ID"] for row in read_rows(data / "pone.0319606.s002.xlsx", ["Patient_ID", "AHI_post"])}
    sessions = sum(1 for _ in read_rows(data / "pone.0319606.s003.xlsx", ["session_id", "time_asleep"]))
    print(f"Baseline subject IDs: {len(baseline)}")
    print(f"CPAP subject IDs: {len(followup)}; also in baseline: {len(baseline & followup)}")
    print(f"Radar session summary rows: {sessions}")

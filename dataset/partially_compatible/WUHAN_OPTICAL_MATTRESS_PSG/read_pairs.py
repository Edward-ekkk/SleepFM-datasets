"""Read paired summary measurements in the optical mattress validation cohort."""
from pathlib import Path
from openpyxl import load_workbook


def read_validation(path=None):
    path = path or Path(__file__).parent / "data" / "peerj-12-17570-s002.xlsx"
    workbook = load_workbook(path, read_only=True, data_only=True)
    fields = ("AHI by PSG", "AHI by mattress", "Sleep time  by PSG", "Sleep time by mattress")
    try:
        rows = workbook["Sheet1"].values
        header = next(rows)
        indices = [header.index(f) for f in fields]
        paired = []
        for row in rows:
            values = [row[i] for i in indices]
            if all(v is None for v in values):
                continue
            if any(v is not None and not isinstance(v, (float, int)) for v in values):
                raise ValueError("Unexpected value in validation summary")
            paired.append(dict(zip(("psg_ahi","mattress_ahi","psg_sleep_time","mattress_sleep_time"), values)))
        return paired
    finally:
        workbook.close()


if __name__ == "__main__":
    print(len(read_validation()), "paired validation rows")

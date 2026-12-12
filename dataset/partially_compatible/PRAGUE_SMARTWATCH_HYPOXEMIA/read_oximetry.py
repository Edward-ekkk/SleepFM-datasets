"""Read smartwatch/reference pairs from the authors' three hypoxemia workbooks."""
from pathlib import Path
from openpyxl import load_workbook


def read_measurements(path):
    # An open file also works if the caller has not adopted the original .xlsx suffix.
    with Path(path).open("rb") as original:
        workbook = load_workbook(original, read_only=True, data_only=True)
        try:
            cells = list(workbook["List1"].values)
        finally:
            workbook.close()
    participants = cells[0][2:20]
    if tuple(participants) != tuple(range(1, 19)) or cells[18][2:20] != participants:
        raise ValueError("Unexpected participant headers in the original workbook")
    for i in range(1, 17):
        watch, reference = cells[i], cells[i + 18]
        for col, subject in enumerate(participants, 2):
            yield dict(subject=subject, scheduled_measurement=i, watch_spo2=watch[col],
                       reference_spo2=reference[col], watch_interval=watch[:2],
                       reference_interval=reference[:2], same_interval=watch[:2]==reference[:2])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", type=Path)
    vals = list(read_measurements(parser.parse_args().xlsx))
    print("Scheduled measurements:", len(vals))
    print("Numeric pairs with matching interval labels:", sum(r["same_interval"] and all(isinstance(r[k], (int, float)) for k in
          ("watch_spo2", "reference_spo2")) for r in vals))

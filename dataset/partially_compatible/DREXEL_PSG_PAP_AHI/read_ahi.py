"""Read paired, patient-level PSG/PAP summary indices from Agrawal et al. (2017)."""
from pathlib import Path

from openpyxl import load_workbook


def paired_ahi(path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(workbook["CorrelatingPolysomno_DATA_LABEL"].values)
        headings = [str(h).strip() for h in next(rows)]
        columns = [headings.index(key) for key in (
            "Serial Number", "AHI at optimal pressure", "PAP device AHI",
            "Days of reported data",
        )]
        for row in rows:
            serial, psg, device, days = (row[index] for index in columns)
            if all(isinstance(v, (int, float)) for v in (psg, device)):
                yield dict(serial_number=serial, psg_ahi_at_optimal_pressure=psg,
                           pap_ahi_over_followup=device, days_of_followup=days)
    finally:
        workbook.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", nargs="?", type=Path,
                        default=Path(__file__).parent / "data" / "S1 Dataset.xlsx")
    args = parser.parse_args()
    print("Participants with both indices:", sum(1 for _ in paired_ahi(args.xlsx)))

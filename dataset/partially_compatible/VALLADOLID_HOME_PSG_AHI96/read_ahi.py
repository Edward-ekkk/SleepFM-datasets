"""Read the paired AHI tables from Álvarez et al. (2020). Requires openpyxl."""
from pathlib import Path
from openpyxl import load_workbook


MODELS = (
    ("Single-channel SpO2 model", "spo2"),
    ("Single-channel Airflow model", "nasal_pressure"),
    ("Dual-channel SpO2+AF model", "spo2_and_nasal_pressure"),
)


def read_paired_ahi(directory=None):
    directory = Path(directory) if directory is not None else Path(__file__).parent / "data"
    subjects = {}
    for number, (sheet, model) in enumerate(MODELS, start=1):
        path = directory / f"41598_2020_62223_MOESM{number}_ESM.xlsx"
        workbook = load_workbook(path, read_only=True, data_only=True)
        seen = set()
        try:
            rows = workbook[sheet].values
            if tuple(column.strip() for column in next(rows)) != ("ID (test dataset)", "Actual AHI", "Estimated AHI"):
                raise ValueError(f"Unexpected headings in {path.name}")
            for subject, actual, estimated in rows:
                if not subject or subject in seen or not all(isinstance(v, (int, float)) for v in (actual, estimated)):
                    raise ValueError(f"Missing or duplicate ID, or nonnumeric AHI in {path.name}")
                seen.add(subject)
                if number == 1:
                    subjects[subject] = {"id": subject, "reference_ahi": actual}
                if subject not in subjects or subjects[subject]["reference_ahi"] != actual:
                    raise ValueError(f"Reference AHI or ID mismatch in {path.name}")
                subjects[subject][model] = estimated
            if seen != subjects.keys():
                raise ValueError(f"Different test subjects in {path.name}")
        finally:
            workbook.close()
    return list(subjects.values())


if __name__ == "__main__":
    print(f"{len(read_paired_ahi())} paired reference and published model AHI rows")

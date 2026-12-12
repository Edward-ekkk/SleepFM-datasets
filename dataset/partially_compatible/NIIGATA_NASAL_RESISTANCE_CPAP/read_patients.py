"""Read Fujito et al.'s anonymized diagnostic and CPAP workbook. Requires openpyxl."""
from pathlib import Path
from openpyxl import load_workbook


def read_patients(path=None):
    path = path or Path(__file__).parent / "data" / "pone.0283070.s002.xlsx"
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = workbook["Sheet1"].values
        next(rows)
        groups, labels = next(rows), next(rows)
        group = ""
        keys = []
        for heading, label in zip(groups, labels):
            if heading is not None:
                group = heading.strip()
            keys.append((group, label.strip()))
        if len(set(keys)) != len(keys) or keys[0] != ("", "ID") or ("Diagnostic PSG test", "AHI") not in keys:
            raise ValueError("Unexpected patient table layout")
        seen = set()
        patients = []
        for row in rows:
            if row[0] is None or row[0] in seen:
                raise ValueError("Missing or duplicate participant ID")
            seen.add(row[0])
            patients.append(dict(zip(keys, row)))
        return patients
    finally:
        workbook.close()


if __name__ == "__main__":
    patients = read_patients()
    print(f"{len(patients)} participants; {sum(isinstance(r[('Diagnostic PSG test', 'AHI')], (int, float)) for r in patients)} diagnostic AHI values")

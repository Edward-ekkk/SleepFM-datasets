"""Read the published clinical endpoints from Unicamp FOSQ-10. Requires openpyxl."""
import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook


FIELDS = ("Sujeitos", "IAH", "IA", "IHIP", "Efic. Sono", "Ind Desp", "Waso", "Sat O2 min", "Sat O2 med", "T 90")


def read_psg_summary(path):
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".xlsx")]
            if len(names) != 1:
                raise ValueError("Expected one original XLSX file in the Dataverse archive")
            source = BytesIO(archive.read(names[0]))
    else:
        source = path
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        rows = workbook["Dados polissonográficos"].values
        header = next(rows)
        indices = [header.index(field) for field in FIELDS]
        result = []
        seen = set()
        for row in rows:
            values = [row[i] for i in indices]
            if values[0] is None or values[0] in seen:
                raise ValueError("Missing or duplicate study row ID")
            seen.add(values[0])
            result.append(dict(zip(FIELDS, values)))
        return result
    finally:
        workbook.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook_or_zip")
    data = read_psg_summary(parser.parse_args().workbook_or_zip)
    print(len(data), "study rows")
    for field in FIELDS[1:]:
        print(field, sum(isinstance(row[field], (float, int)) for row in data))

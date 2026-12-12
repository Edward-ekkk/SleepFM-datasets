"""Read study-level reference outcomes for individual patients from PLOS S2 Table."""
import io
from pathlib import Path
import xlrd


def read_patients(path):
    book = xlrd.open_workbook(str(path), on_demand=True, logfile=io.StringIO())
    try:
        sheet = book.sheet_by_name("patients")
        fields = ("A/A", "AHI", "AI", "HI", "TST", "T90")
        indices = [sheet.row_values(0).index(f) for f in fields]
        for row in range(1, sheet.nrows):
            values = []
            for col in indices:
                cell = sheet.cell(row, col)
                if cell.ctype == xlrd.XL_CELL_NUMBER:
                    values.append(cell.value)
                elif cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    values.append(None)
                else:
                    raise ValueError(f"Unexpected cell type at row {row+1}, column {col+1}")
            yield dict(zip(fields, values))
    finally:
        book.release_resources()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xls", type=Path, nargs="?", default=Path(__file__).parent / "data" / "S2 Table.xls")
    records = list(read_patients(parser.parse_args().xls))
    print("Patient rows:", len(records), "AHI:", sum(r["AHI"] is not None for r in records),
          "TST:", sum(r["TST"] is not None for r in records))

"""Read reported distributions without assuming patient alignment across columns."""
from pathlib import Path
import xlrd


def read_distributions(path=None):
    path = path or Path(__file__).parent / "data" / "mmc1.xls"
    book = xlrd.open_workbook(str(path), on_demand=True)
    try:
        ws = book.sheet_by_name("Boxplots")
        result = {}
        for i in range(ws.ncols):
            title = ws.cell_value(0, i)
            if title in result or not title:
                raise ValueError("Column without a unique measurement name")
            result[title] = [c.value for c in ws.col(i)[1:] if c.ctype == xlrd.XL_CELL_NUMBER]
        return result
    finally:
        book.release_resources()


if __name__ == "__main__":
    print({k: len(v) for k, v in read_distributions().items() if k.startswith("Hypopnea")})

"""Print aggregate file schemas for three public clinical supplements.

Pass the publisher's unmodified ZIP, SAV or XLSX path. Install pyreadstat
and openpyxl. No participant identifiers or data rows are printed.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile


def numeric(value):
    return type(value) in (int, float)


def summarize(path, manifest):
    payload = path.read_bytes()
    digest = sha256(payload).hexdigest()
    item = next((x for x in manifest if x["sha256"] == digest), None)
    if item is None:
        raise ValueError("The input does not match any of the three original supplements.")
    result = {"source": item["source"], "bytes": len(payload), "sha256": digest}
    if item["type"] == "xlsx":
        import openpyxl
        book = openpyxl.load_workbook(BytesIO(payload), read_only=True, data_only=True)
        try:
            result["sheets"] = [{"name": s.title, "rows_including_header": s.max_row,
                                 "columns": s.max_column} for s in book]
            rows = book["Database D1"].values
            header = next(rows)
            before, after = header.index("AHI_before"), header.index("AHI_after")
            result["D1_complete_AHI_pairs"] = sum(numeric(r[before]) and numeric(r[after]) for r in rows)
        finally:
            book.close()
    else:
        import pyreadstat
        if item["type"] == "zipped_sav":
            with ZipFile(BytesIO(payload)) as z:
                (member,) = [name for name in z.namelist() if name.lower().endswith(".sav")]
                payload = z.read(member)
        _, meta = pyreadstat.read_sav(BytesIO(payload), metadataonly=True)
        result.update(rows=meta.number_rows, columns=meta.number_columns,
                      summary_fields=[k for k in item["fields"] if k in meta.column_names])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    manifest = json.loads(Path(__file__).with_name("originals.json").read_bytes())
    print(json.dumps(summarize(args.file, manifest), ensure_ascii=False, indent=2))

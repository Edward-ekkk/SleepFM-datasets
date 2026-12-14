"""Verify the six public files listed in clinical.json, without saving patient rows."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from io import BytesIO
import json
import sys

def inspect(data, name):
    out = {"bytes": len(data), "sha256": sha256(data).hexdigest()}
    if name.endswith(".rar"):
        import libarchive
        prefixes = {"Signal ID: User markers": "user_markers",
                    "Signal ID: SchlafProfil": "sleep_profile",
                    "date,minute,activeness,mode": "wrist_activity",
                    "Actiware Export": "actiware"}
        counts = Counter()
        with libarchive.memory_reader(data) as archive:
            for item in archive:
                if not item.isfile:
                    continue
                raw = b"".join(item.get_blocks())
                if len(raw) != item.size:
                    raise ValueError("incomplete member")
                head = raw[:80].decode("utf-8-sig", errors="replace")
                counts[next((v for k,v in prefixes.items() if head.startswith(k)), "unclassified")] += 1
        out["members_by_header"] = dict(counts)
        return out
    import unicodedata
    def summary(row, number):
        normalized = [unicodedata.normalize("NFKC", str(x)).strip().lower() for x in row if x is not None]
        return {"sheet_number": number, "nonblank_header_cells": sum(bool(x) for x in normalized),
                "has_ahi_field": any(x == "ahi" or x.startswith("ahi ") for x in normalized)}
    if name.endswith(".xls"):
        import xlrd
        book = xlrd.open_workbook(file_contents=data)
        out["headers"] = [summary(s.row_values(0), i) for i,s in enumerate(book.sheets(),1)]
    else:
        import openpyxl
        book = openpyxl.load_workbook(BytesIO(data), data_only=True, read_only=True)
        line = {"pone.0211455.s001.xlsx": 3, "pone.0211455.s002.xlsx": 2}.get(name, 1)
        out["headers"] = [summary(next(s.iter_rows(min_row=line,max_row=line,values_only=True), ()),i)
                          for i,s in enumerate(book,1)]
        book.close()
    return out

def main():
    import requests
    here = Path(__file__).resolve().parent
    sources = json.loads((here / "clinical.json").read_bytes())
    for src in sources:
        for f in src["files"]:
            if len(sys.argv) == 2:
                data = (Path(sys.argv[1])/f["name"]).read_bytes()
            else:
                with requests.get(f["url"], timeout=(10,45), stream=True) as res:
                    res.raise_for_status()
                    data = res.raw.read(f["bytes"]+1, decode_content=True)
            if len(data)!=f["bytes"] or sha256(data).hexdigest()!=f["sha256"]:
                raise ValueError("file changed: " + f["name"])
            result = inspect(data, f["name"])
            if any(f[k]!=v for k,v in result.items()):
                raise ValueError("structure changed: " + f["name"])
            print(src["source_id"], f["name"], result["bytes"], result["sha256"])

if __name__ == "__main__":
    main()

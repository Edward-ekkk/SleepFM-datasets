"""Verify the published attachments. Report structure only, never participant rows.

python check_materials.py [directory of files named as on PMC or by manifest key]
Omit the directory for in-memory access to the 20 official URLs. Requires openpyxl.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree
from zipfile import ZipFile
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent

def layout(ext, blob):
    obj = dict(format=ext)
    if ext == "PDF":
        if not blob.startswith(b"%PDF-") or b"%%EOF" not in blob[-4096:]:
            raise ValueError("Invalid PDF envelope")
    elif ext == "PNG":
        if not blob.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Invalid PNG signature")
    elif ext in ("DOCX", "XLSX", "ZIP"):
        with ZipFile(BytesIO(blob)) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP integrity failure")
            if ext == "DOCX":
                root = ElementTree.fromstring(z.read("word/document.xml"))
                obj["tables"] = sum(t.tag.endswith("}tbl") for t in root.iter())
                obj["images"] = sum(s.startswith("word/media/") for s in z.namelist())
            elif ext == "XLSX":
                wb = load_workbook(BytesIO(blob), data_only=True, read_only=True)
                try:
                    obj["sheets"] = []
                    for sheet in wb.worksheets:
                        rows = list(sheet.values)
                        fields = dict(rows=len(rows), columns=max(map(len,rows),default=0))
                        if sheet.title=="Data" and rows and rows[0][0:2]==("Sex","Age_group"):
                            fields.update(variables=list(rows[0]),data_rows=sum(any(v is not None for v in r) for r in rows[1:]))
                        obj["sheets"].append(fields)
                finally:
                    wb.close()
            else:
                obj["members"] = [layout(Path(m.filename).suffix[1:].upper(),z.read(m))
                                  for m in z.infolist() if not m.is_dir()]
    else:
        raise ValueError(ext)
    return obj

def inspect_files(folder=None):
    inputs = json.loads((HERE/"downloads.json").read_bytes())
    def inspect(item):
        key, row = item
        if folder is None:
            with urlopen(row["url"], timeout=90) as stream:
                blob = stream.read(row["read_bytes"]+1)
        else:
            file = folder / row["filename"]
            blob = (file if file.is_file() else folder/key).read_bytes()
        if len(blob)!=row["read_bytes"] or sha256(blob).hexdigest()!=row["sha256"]:
            raise ValueError("Changed file "+key)
        return key,layout(row["format"],blob)
    with ThreadPoolExecutor(3) as pool:
        return dict(pool.map(inspect,inputs.items()))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",nargs="?",type=Path)
    args = parser.parse_args()
    results = inspect_files(args.directory)
    if results!=json.loads((HERE/"checked.json").read_bytes()):
        raise ValueError("File structure differs from checked scope")
    print(len(results),"verified, no patient rows exported")

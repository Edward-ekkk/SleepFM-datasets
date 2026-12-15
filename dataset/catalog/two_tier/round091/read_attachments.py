"""Read Mendeley tables and validate original bytes. Do not print individual rows."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO,StringIO
import argparse
import csv
import json
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile

import requests
import xlrd
import openpyxl

HERE=Path(__file__).resolve().parent


def data(row,cache):
    h=row["sha256"]
    if cache is not None and (cache/h).is_file():
        content=(cache/h).read_bytes()
    else:
        r=requests.get(row["url"],timeout=(12,60))
        r.raise_for_status()
        content=r.content
    if len(content)!=row["bytes"] or sha256(content).hexdigest()!=h:
        raise ValueError(row["filename"]+" provider digest/size mismatch")
    return content


def workbook(rows):
    nonempty=0
    columns=0
    cells=0
    for line in rows:
        used=[j for j,v in enumerate(line,1) if v not in ("",None)]
        if used:
            nonempty+=1
            columns=max(columns,max(used))
            cells+=len(used)
    return dict(nonempty_rows=nonempty,last_populated_column=columns,nonempty_cells=cells)


def parse(row,raw):
    ext=Path(row["filename"]).suffix
    if ext==".xls":
        b=xlrd.open_workbook(file_contents=raw)
        return dict(sheets=[workbook(sheet.row_values(i) for i in range(sheet.nrows)) for sheet in b.sheets()])
    if ext==".xlsx":
        b=openpyxl.load_workbook(BytesIO(raw),read_only=True,data_only=True,keep_links=False)
        tables=[]
        for sheet in b:
            sheet.reset_dimensions()
            tables.append(workbook(sheet.iter_rows(values_only=True)))
        b.close()
        return dict(sheets=tables)
    if ext==".csv":
        reader=csv.DictReader(StringIO(raw.decode("utf-8-sig")))
        rows=list(reader)
        assert all(None not in x and None not in x.values() for x in rows)
        keys=Counter(x["patient_primarykey"] for x in rows)
        assert "" not in keys
        return dict(columns=reader.fieldnames,rows=len(rows),distinct_rows=len(set(tuple(x.values()) for x in rows)),
            distinct_key_strings=len(keys),repeated_keys=sum(v>1 for v in keys.values()),
            rows_with_repeated_keys=sum(v for v in keys.values() if v>1),
            distinct_ahi_strings=len({x["ahi_score"] for x in rows}))
    if ext==".docx":
        with ZipFile(BytesIO(raw)) as z:
            text=" ".join(ElementTree.fromstring(z.read("word/document.xml")).itertext())
        return dict(synthetic_keys="synthetic composite keys" in text,
                    points_to_audio_project="github.com/SebasTS15/Sleep-Apnea-Detection-Model" in text)
    return dict(binary_only=True)


def run(cache):
    items=json.loads((HERE/"attachments.json").read_bytes())
    assert len({r["url"] for r in items})==len(items)
    unique={row["sha256"]:row for row in items}
    with ThreadPoolExecutor(3) as pool:
        content=dict(zip(unique,pool.map(lambda x:data(x,cache),unique.values())))
    inspection={h:parse(r,content[h]) for h,r in unique.items()}
    sources={}
    for key in dict.fromkeys(t["source"] for t in items):
        group=[r for r in items if r["source"]==key]
        hashes=list(dict.fromkeys(r["sha256"] for r in group))
        fn=defaultdict(set)
        for r in group:
            fn[r["filename"]].add(r["sha256"])
        tables=[s for h in hashes for s in inspection[h].get("sheets",[])]
        summary=dict(entries=len(group),unique_files=len(hashes),unique_bytes=sum(len(content[k]) for k in hashes),
           file_types=Counter(Path(r["filename"]).suffix for r in group),sheets=len(tables),
           sheets_with_content=sum(s["nonempty_rows"]>0 for s in tables),
           same_name_different_hashes={name:len(v) for name,v in fn.items() if len(v)>1},
           workbooks_with_spo2_in_name=sum("spo2" in r["filename"].lower() for r in group),
           distinct_spo2_numeric_prefixes=len({re.match(r"\d+",r["filename"])[0] for r in group
                                  if "spo2" in r["filename"].lower() and re.match(r"\d+",r["filename"])}))
        sources[key]=summary
    return dict(urls=len(items),distinct_files=len(content),total_distinct_bytes=sum(map(len,content.values())),
        sources=sources,inspections=inspection,scope="Read once per distinct SHA-256. XLS, XLSX, CSV and DOCX parsed. TXT and OPJ verified as bytes only.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--cache",type=Path,help="Optional directory of files named by the provider SHA-256")
    args=p.parse_args()
    result=run(args.cache)
    print(result["sources"])
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

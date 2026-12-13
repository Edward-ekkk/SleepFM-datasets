"""Extract the published four-channel name mapping across the eight source cohorts."""
import argparse
from hashlib import md5,sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook

ROWS = {"airflow","cannula_flow","nasal_pressure","thermistor","nasal_flow","oral_flow","abdomen","thorax","sum","oxstat","spo2","sao2"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    content=args.archive.read_bytes()
    assert len(content)==149644 and md5(content).hexdigest()=="2ddedc416c0c8ceb61ff4b5fb2c9bc2a"
    with ZipFile(BytesIO(content)) as archive:
        (name,)=[n for n in archive.namelist() if n.endswith("/harmonized/Biosignal_schema.xlsx")]
        payload=archive.read(name)
    book=load_workbook(BytesIO(payload),read_only=True,data_only=True)
    rows=iter(book.active.values)
    header=next(rows)
    assert header[:3]==("Type","Harmonized Name","Harmonization sampling rate (Hz)")
    cohorts=list(header[3:])
    assert cohorts==["ABC","APPLE","CFS","MESA","MrOS","SHHS","SOF","WSC"]
    mapping={}
    for _,key,target_hz,*cells in rows:
        if str(key).lower() not in ROWS:
            continue
        mapping[key.lower()]={"harmonization_hz":target_hz,"cohort_labels":dict(zip(cohorts,cells))}
    assert mapping.keys()==ROWS
    result=dict(source_doi="10.5281/zenodo.21090107",version="v1.0.0",archive_sha256=sha256(content).hexdigest(),
                workbook_member=name,workbook_sha256=sha256(payload).hexdigest(),cohorts=cohorts,fields=mapping)
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()

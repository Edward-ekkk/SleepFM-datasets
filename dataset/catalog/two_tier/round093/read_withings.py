"""Read the published grouped table, not row-level measurements."""
from pathlib import Path
from collections import Counter
from hashlib import sha256,md5
from io import BytesIO
from datetime import datetime
import argparse,json
import requests
import openpyxl

HERE=Path(__file__).resolve().parent
URL='https://zenodo.org/api/records/18254262/files/Table_1_summary_measure_V002.xlsx/content'
EXPECTED='a8b5b1dd2e72b6731389da09d83a1814'

def inspect(cache=None):
    if cache is not None:body=cache.read_bytes()
    else:
        r=requests.get(URL,timeout=(15,55));r.raise_for_status()
        body=r.content
    assert len(body)==229532 and md5(body).hexdigest()==EXPECTED
    book=openpyxl.load_workbook(BytesIO(body),read_only=True,data_only=True)
    assert len(book.worksheets)==1
    rows=book.active.values
    cols=next(rows)
    assert cols[:6]==('Age','area','gender','Bmi','Biomarkers','n_group')
    counts=Counter()
    age_dates=0
    for row in rows:
        key=row[4]
        assert isinstance(key,str) and len(row)>=6
        counts[key]+=1
        age_dates+=int(isinstance(row[0],datetime))
    out=dict(source='https://zenodo.org/records/18254262',url=URL,license='CC BY-NC 4.0',
        status=200,bytes=len(body),sha256=sha256(body).hexdigest(),md5=EXPECTED,
        sheet=book.active.title,columns=cols,group_rows=sum(counts.values()),biomarkers=counts,age_cells_read_as_date=age_dates)
    book.close()
    return out

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--file',type=Path)
    report=inspect(cli.parse_args().file)
    print(report['group_rows'],report['age_cells_read_as_date'],report['biomarkers'])
    (HERE/'withings.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')

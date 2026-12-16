"""Read the published group trends. No interpolation, individual labels or raw PSG."""
from pathlib import Path
from hashlib import sha256
import datetime
import json
import math
import openpyxl

def read_tables(path):
    wb=openpyxl.load_workbook(path,read_only=True,data_only=True,keep_links=False)
    try:
        assert len(wb.worksheets) in (2,4) and wb.sheetnames[0].strip()=='Basic information'
        for sheet in wb.worksheets[1:]:
            rows=sheet.values
            names=list(next(rows))
            assert len(names)==11 and names[0].strip().lower()=='time'
            values=[]
            for r in rows:
                t=r[0]
                assert isinstance(t,(datetime.datetime,datetime.time)) and not t.second and not t.microsecond
                offset=(60*t.hour+t.minute-23*60)%1440
                assert offset==len(values)*10
                assert all(v is None or isinstance(v,(int,float))and math.isfinite(v)for v in r[1:])
                values.append([offset,*r[1:]])
            assert len(values)==46
            yield sheet.title, ['minutes_from_2300',*names[1:]], values
    finally:
        wb.close()

def check(path):
    return [{'sheet':name,'points':len(values),'numeric_columns':len(header)-1,
             'step_minutes':10,'first_minute':values[0][0],'last_minute':values[-1][0],
             'missing_values':sum(v is None for r in values for v in r[1:])}
            for name,header,values in read_tables(path)]

if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:
        f=Path(arg)
        digest=sha256(f.read_bytes()).hexdigest()
        meta=json.loads(Path(__file__).with_name('parameters.json').read_text(encoding='utf8'))
        entry,=[v for v in meta['versions'] if v['sha256']==digest]
        assert entry['tables']==check(f)
        print(entry['version'],entry['tables'])

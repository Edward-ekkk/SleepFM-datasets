"""Reproduce published supplemental-file checks without copying rows or dates."""
import csv
import hashlib
import io
import json
from pathlib import Path
from statistics import median
from xml.etree import ElementTree
from zipfile import ZipFile

BASE=Path(__file__).resolve().parent
def load(name):
    return json.loads((BASE/name).read_text('utf8'))
def table(payload):
    import openpyxl
    book=openpyxl.load_workbook(io.BytesIO(payload),read_only=True,data_only=True,keep_links=False)
    try:
        assert len(book.worksheets)==1
        page=book.worksheets[0]
        row_iterator=page.values
        heads=next(row_iterator)
        assert len(heads)==len(set(heads))
        rows=[dict(zip(heads,record))for record in row_iterator if any(v is not None for v in record)]
        return dict(worksheet=page.title,nonempty_rows=len(rows),columns=len(heads)),rows
    finally:
        book.close()
def severity(x):return sum(x>=t for t in [5,15,30])
def compare(rows):
    matrix=[[0]*4 for _ in range(4)]
    differences=[]
    for r in rows:
        a,b=r['ahi'],r['auto_ahi']
        assert a>=0 and b>=0
        assert abs((b-a)-r['ALahi_PSGahi_dif'])<.001
        matrix[severity(a)][severity(b)]+=1
        differences.append(b-a)
    counts=[sum(matrix[j][k]for j in range(4)for k in range(4)if condition(k,j))for condition in
            [lambda x,y:x==y,lambda x,y:x<y,lambda x,y:x>y]]
    assert sum(counts)==len(rows)
    return dict(n=len(rows),PSG_by_ApneaLink=matrix,same=counts[0],lower=counts[1],higher=counts[2],
                agreement_pct=round(100*counts[0]/len(rows),2),
                median_device_minus_PSG=round(median(differences),3))
def summarize(rows):
    from datetime import datetime
    valid=[r for r in rows if r['ahi'] is not None and r['auto_ahi'] is not None]
    assert len(rows)==62 and len(valid)==57
    assert len(set(tuple(r.values())for r in rows))==len(rows)
    assert all((r['psgdate']is None)==(r['ahi']is None)for r in rows)
    assert all(all(isinstance(r[f],datetime)for f in ['psgdate','sleep_apnealinkdate','apnea_linkdate'])for r in valid)
    dates={}
    for f in ['sleep_apnealinkdate','apnea_linkdate']:
        gaps=[(r['psgdate'].date()-r[f].date()).days for r in valid]
        dates[f]=dict(same_calendar_date=gaps.count(0),negative_interval=sum(t<0 for t in gaps),
                      median_absolute_days=median(map(abs,gaps)),over_30_days=sum(abs(t)>30 for t in gaps))
    agree=[r for r in valid if r['sleep_apnealinkdate'].date()==r['apnea_linkdate'].date()]
    same_protocol=[r for r in agree if 1<=(r['psgdate'].date()-r['apnea_linkdate'].date()).days<=14]
    strata={s:compare([r for r in valid if r['in_hospital']==s])for s in ['In Lab PSG','Ambulatory PSG']}
    assert sum(v['n']for v in strata.values())==len(valid)
    return dict(missing_psg=len(rows)-len(valid),identical_full_rows=0,dates=dates,
                disagreed_device_dates=len(valid)-len(agree),all_paired=compare(valid),settings=strata,
                exploratory_only_agreeing_dates_and_PSG_1_to_14_days_later=compare(same_protocol),
                interpretation='Published AHI categories on different nights. No TimeBase inference or same-night contrast.')
def inspect(file_id,b):
    if file_id in [7986223,7986244]:
        doc,rows=table(b)
        if file_id==7986223:doc['paired']=summarize(rows)
        return doc
    ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    with ZipFile(io.BytesIO(b))as z:
        assert z.testzip() is None
        doc=ElementTree.fromstring(z.read('word/document.xml'))
        return dict(tables=len(list(doc.iter(ns+'tbl'))),drawings=len(list(doc.iter(ns+'drawing'))))
def verify(row,b):
    assert row['bytes']==len(b) and row['http']==200
    assert hashlib.sha256(b).hexdigest()==row['sha256']
    assert hashlib.md5(b).hexdigest()==row['md5']
    assert row['observed']==inspect(row['file_id'],b)
def main():
    import requests
    for row in load('attachments.json'):
        assert row['url']=='https://ndownloader.figshare.com/files/'+str(row['file_id'])
        r=requests.get(row['url'],timeout=(10,40))
        r.raise_for_status()
        verify(row,r.content)
        print(row['file_id'],row['observed'])
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    main()

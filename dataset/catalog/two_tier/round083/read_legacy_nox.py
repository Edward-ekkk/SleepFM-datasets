"""Inventory Nox's public PG teaching directories and inspect four native channel clocks and score provenance.

Reads selected files in memory. Exports aggregate data, hashes and relative times only.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import struct
import time
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
import zlib

from bs4 import BeautifulSoup
import requests

INDEX="https://support.noxmedical.com/hc/en-us/sections/201822583-PG-Demonstration-Recordings"
TERMS="https://noxmedical.com/legal-disclaimer/"
LEADS=("nasal pressure.ndf","thorax.ndf","abdomen.ndf","spo2.ndf")
FORMATS={"Byte":1,"ByteMuLaw":1,"Int16":2,"UInt32":4,"Int32":4,"Double":8}


def html(url):
    for i in range(3):
        try:
            r=requests.get(url,timeout=(20,50));r.raise_for_status()
            return BeautifulSoup(r.content,"html.parser")
        except (requests.Timeout,requests.ConnectionError):
            if i==2:raise
            time.sleep(2**i)


def links():
    page=html(INDEX)
    return [(a.get_text(strip=True),urljoin(INDEX,a["href"])) for a in page.find_all("a",href=True)
            if "/articles/" in a["href"] and a.get_text(strip=True).startswith(("Adult ","Child "))]


def list_folder(page):
    drive=next(a["href"] for a in html(page).find_all("a",href=True)
               if "drive.google.com" in a["href"] and "download" in a.get_text(strip=True).lower())
    soup=html(drive);files={}
    for tr in soup.select("tr[data-id]"):
        tip=tr.select_one("[data-tooltip]")
        if tip:
            name=tip["data-tooltip"].rsplit(" ",1)[0].lower()
            if name in files:raise ValueError("Duplicate displayed filename")
            files[name]=tr["data-id"]
    if not files:raise ValueError("No public files listed")
    return drive,soup.title.get_text(strip=True).removesuffix(" - Google Drive"),files


def download(fid):
    for i in range(3):
        try:
            with requests.get("https://drive.usercontent.google.com/download",params={"id":fid,"export":"download","confirm":"t"},
                              stream=True,timeout=(20,60)) as r:
                r.raise_for_status()
                if r.headers.get("Content-Type","").startswith("text/html"):
                    raise ValueError("Expected a public binary file")
                out=bytearray()
                for chunk in r.iter_content(256*1024):
                    out.extend(chunk)
                    if len(out)>45*1024*1024:raise ValueError("Unexpected file size")
            return bytes(out)
        except (requests.Timeout,requests.ConnectionError,requests.exceptions.ChunkedEncodingError):
            if i==2:raise
            time.sleep(2**i)


def identity(b):
    return dict(bytes=len(b),sha256=sha256(b).hexdigest(),crc32=f"{zlib.crc32(b):08x}")


def clock(data):
    if data[:4]!=b"NOX\x03":raise ValueError("Unsupported NDF signature")
    pos=4;start=None;blocks=[];xmlfs=None;rate=None;fmt=None;unit=None
    while pos<len(data):
        typ,n=struct.unpack_from("<HI",data,pos);beg=pos+6;pos=beg+n
        if pos>len(data):raise ValueError("Truncated block")
        if typ==256:
            header=ET.fromstring(data[beg:pos].decode("utf-16le").strip("\x00"))
            fmt=header.findtext("Format");unit=header.findtext("Unit");xmlfs=float(header.findtext("SamplingRate"))
            if fmt not in FORMATS or not 0<xmlfs<10000:raise ValueError("Unsupported native header")
        elif typ==512:
            start=datetime.strptime(data[beg:pos].decode("utf-16le").strip("\x00"),"%Y%m%dT%H%M%S.%f")
            rate=None
        elif typ==514:
            if n!=8:raise ValueError("Invalid sample rate field")
            rate=struct.unpack_from("<d",data,beg)[0]
        elif typ==513:
            if not start or not fmt or n%FORMATS[fmt]:raise ValueError("Missing clock or invalid native payload")
            sample_count=n//FORMATS[fmt]
            # Some files carry a measured rate for each acquisition block.
            hz=xmlfs if rate is None else rate
            if not 0<hz<10000:raise ValueError("Invalid native sample rate")
            if sample_count:blocks.append((start,sample_count,hz))
    if not blocks:raise ValueError("No nonempty data blocks")
    first=blocks[0][0]
    intervals=[((s-first).total_seconds(),(s-first).total_seconds()+n/hz) for s,n,hz in blocks]
    gaps=[b[0]-a[1] for a,b in zip(intervals,intervals[1:])]
    return first,dict(format=fmt,unit=unit,header_hz=xmlfs,sample_rate_min_hz=min(z[2] for z in blocks),
        sample_rate_max_hz=max(z[2] for z in blocks),payload_samples=sum(z[1] for z in blocks),
        data_blocks=len(blocks),sample_support_seconds=sum(n/hz for _,n,hz in blocks),
        elapsed_first_to_latest_block_end_seconds=max(t for _,t in intervals),max_interblock_gap_seconds=max(gaps,default=None))


def score(data):
    con=sqlite3.connect(":memory:")
    try:
        con.deserialize(data);con.execute("pragma query_only=1")
        names={r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        out={}
        for prefix in ("","temporary_"):
            m=prefix+"scoring_marker";k=prefix+"scoring_key"
            if not {m,k}<=names:continue
            cols={tbl:[r[1] for r in con.execute(f'pragma table_info("{tbl}")')] for tbl in (m,k)}
            cond="and coalesce(m.is_deleted,0)=0" if "is_deleted" in cols[m] else ""
            sql=f"select m.type,k.type,m.starts_at,m.ends_at from {m} m left join {k} k on k.id=m.key_id where m.ends_at>m.starts_at {cond}"
            manual=[];counts=Counter()
            for event,source,start,end in con.execute(sql):
                name=str(event).casefold()
                if not any(key in name for key in ("apnea","apnoea","hypop")):continue
                kind=(source or "unspecified").casefold()
                kind=kind if kind in {"manual","automatic","automated","analysis","user","system"} else "other"
                counts[kind]+=1
                if kind=="manual":manual.append((name,start,end))
            norm=json.dumps(sorted(manual),ensure_ascii=True,separators=(",",":")).encode("ascii")
            out[m]=dict(schema=cols,positive_respiratory_rows=dict(sorted(counts.items())),
                        distinct_positive_manual_type_start_end=len(set(manual)),
                        manual_interval_multiset_sha256=sha256(norm).hexdigest() if manual else None)
        other=[]
        for table in names:
            # Query column *names* only, never accounts or participant metadata.
            safe=table.replace('"','""')
            if any(x in table.lower() for x in ("scor","annot","final","report","review")):
                c=[v[1] for v in con.execute(f'pragma table_info("{safe}")')]
                hits=[x for x in c if any(s in x.lower() for s in ("final","signoff","signed","review","approv","scorer"))]
                if hits:other.append(dict(table=table,fields=sorted(hits)))
        return dict(tables=out,other_scoring_related_possible_signoff_columns=sorted(other,key=lambda x:x['table']))
    finally:con.close()


def review(link):
    title,page=link;drive,description,files=list_folder(page)
    item=dict(label=title,provider_url=page,official_folder=drive,provider_folder_title=description,
              four_lead_filenames_present={k:k in files for k in LEADS},thermal_filename=any("therm" in k for k in files))
    if not title.startswith("Adult"):return item
    db=download(files["data.ndb"]);item["scoring_db"]=dict(**identity(db),**score(db))
    clocks={};starts={}
    for channel in LEADS:
        payload=download(files[channel])
        starts[channel],report=clock(payload);clocks[channel]={**identity(payload),**report}
    origin=min(starts.values())
    for ch,c in clocks.items():c["first_block_start_offset_s"]=(starts[ch]-origin).total_seconds()
    item["native_leads"]=clocks;return item


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);args=p.parse_args()
    listing=links()
    if len(listing)!=8:raise ValueError("The publisher directory has changed")
    with ThreadPoolExecutor(3) as pool:rows=list(pool.map(review,listing))
    out=dict(public_index=INDEX,publisher_terms=TERMS,
             format_reference="https://github.com/jussivirkkala/Noxturnal-NDF/blob/master/ndf.m",records=rows)
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

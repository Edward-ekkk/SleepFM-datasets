"""Read public Nox demonstration ZIP directories and the named SQLite scoring catalog only."""
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin
from zlib import crc32, decompress
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import re
import sqlite3
import struct
from time import sleep
import zipfile

import requests
from bs4 import BeautifulSoup

PAGE = "https://noxmedical.com/resources/"


def byte_range(url, span):
    for attempt in range(3):
        try:
            return fetch_range(url, span)
        except (requests.Timeout,requests.ConnectionError,requests.exceptions.ChunkedEncodingError):
            if attempt==2:
                raise
            sleep(2**attempt)


def fetch_range(url, span):
    # A distinct cache key prevents HTTP intermediaries from confusing two ranges.
    with requests.get(url+"?archive_range="+span, headers={"Range":"bytes="+span},
                      stream=True, timeout=(15,90)) as response:
        response.raise_for_status()
        if response.status_code != 206:
            raise ValueError("Source does not support bounded reads")
        m = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers["Content-Range"])
        assert m
        start, stop, size = map(int, m.groups())
        first,last=span.split("-")
        if first:
            assert (start,stop)==(int(first),int(last))
        else:
            assert stop==size-1 and start==max(0,size-int(last))
        data=response.content
        assert len(data)==stop+1-start
    return start,size,data


def member(url, info, offset):
    start = info.header_offset+offset
    _,_,header = byte_range(url,f"{start}-{start+29}")
    assert header[:4]==b"PK\x03\x04"
    namesize, extra = struct.unpack_from("<HH",header,26)
    at=start+30+namesize+extra
    _,_,body=byte_range(url,f"{at}-{at+info.compress_size-1}")
    assert info.compress_type in (0,8)
    data=decompress(body,-15) if info.compress_type==8 else body
    assert len(data)==info.file_size and crc32(data)==info.CRC
    return data


def inspect(item):
    label,url=item
    start,size,tail=byte_range(url,"-65557")
    with zipfile.ZipFile(BytesIO(tail)) as z:
        entries=z.infolist()
    channels=[dict(name=i.filename.rsplit("/",1)[-1],size=i.file_size,crc32=f"{i.CRC:08x}")
              for i in entries if i.filename.lower().endswith(".ndf")]
    dbs=[i for i in entries if i.filename.rsplit("/",1)[-1].lower()=="data.ndb"]
    if not dbs:
        dbs=[i for i in entries if i.filename.lower().endswith(".ndb")]
    basic=dict(label=label,url=url,archive_bytes=size,archive_members=len(entries),channels=channels)
    if len(dbs)>1:
        basic["primary_db_member_count"]=len(dbs)
        if len({(i.file_size,i.CRC) for i in dbs})==1:
            dbs=dbs[:1]
    if len(dbs)!=1:
        return dict(**basic,score_databases=len(dbs),extensions=sorted({Path(i.filename).suffix.lower() for i in entries}))
    if label.startswith("Demo Studies: Concurrent PSG"):
        chosen={"spo2.ndf","nasendruck.ndf","thorax rip.ndf","bauch-rip.ndf"}
        basic["verified_channel_sha256"]={i.filename.rsplit("/",1)[-1].lower():sha256(member(url,i,start)).hexdigest()
                                      for i in entries if i.filename.rsplit("/",1)[-1].lower() in chosen}
        assert len(basic["verified_channel_sha256"])==4
    db=dbs[0]
    data=member(url,db,start)
    con=sqlite3.connect(":memory:")
    con.deserialize(data)
    con.execute("pragma query_only=1")
    tables=[r[0] for r in con.execute("select name from sqlite_master where type='table'")]
    schema={t:[v[1] for v in con.execute('pragma table_info("'+t.replace('"','""')+'")')]
            for t in tables if any(k in t.lower() for k in ("scor","event","annot"))}
    out=dict(**basic,ndb_bytes=len(data),ndb_sha256=sha256(data).hexdigest(),scoring_schema=schema)
    groups=[]
    for prefix in ("","temporary_"):
        marker=prefix+"scoring_marker"
        key=prefix+"scoring_key"
        if marker not in schema or key not in schema:
            continue
        rows=con.execute(f"""select m.type,k.type,k.name,k.owner,count(*),sum(m.ends_at>m.starts_at)
            from {marker} m left join {key} k on m.key_id=k.id
            where coalesce(m.is_deleted,0)=0 group by m.type,k.type,k.name,k.owner""")
        for typ,kt,name,owner,n,positive in rows:
            if not any(k in str(typ).lower() for k in ("apnea","apnoe","hypop","atem","respir","obstruct","central","artifact")):
                continue
            descriptor=" ".join(str(v).lower() for v in (kt,name,owner))
            key_type=str(kt).lower()
            formal_kind=key_type if key_type in {"automatic","automated","manual","analysis","user","system"} else "other_or_unspecified"
            flags=[k for k in ("automatic","automated","manual","analysis","noxturnal","default") if k in descriptor]
            groups.append(dict(marker_table=marker,event_type=typ,formal_key_type=formal_kind,source_keywords=flags,rows=n,positive_duration_rows=positive))
    out["marker_groups"]=groups
    print(label,len(channels),"channels",len(groups),"groups",flush=True)
    con.close()
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    r=requests.get(PAGE,timeout=45)
    r.raise_for_status()
    soup=BeautifulSoup(r.content,"html.parser")
    links=[(" ".join(a.stripped_strings),urljoin(PAGE,a["href"])) for a in soup.find_all("a",href=True)
           if "demo" in a.get_text(" ",strip=True).lower() and a["href"].endswith(".zip")]
    with ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(inspect,links))
    args.output.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()

"""Check which cohorts actually have respiratory intervals in Cui's public tables."""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile
import zlib

import requests

API = "https://data.mendeley.com/public-api/datasets/tcsh9j9wgf/files?version=2&folder_id=root"


def section(url, start, end, size):
    headers={"Range":f"bytes={start}-{end}", "Accept-Encoding":"identity"}
    with requests.get(url,params={"part":start},headers=headers,stream=True,timeout=45) as response:
        response.raise_for_status()
        assert response.status_code==206 and response.headers["Content-Range"]==f"bytes {start}-{end}/{size}"
        data=response.raw.read(end-start+2)
    assert len(data)==end-start+1
    return data


def load_tables():
    with requests.get(API,headers={"Accept":"application/vnd.mendeley-public-dataset.1+json"},timeout=35) as r:
        r.raise_for_status()
        listing=r.json()
    source=next(m["content_details"] for m in listing if m["filename"]=="mendeley_dataset_v1.0.0.zip")
    size,url=source["size"],source["download_url"]
    assert source["sha256_hash"]=="6d527d997c2de397fed529ab9a840dafc633f41372590ffa069459026ad70bdf"
    tail=size-256*1024
    with ZipFile(BytesIO(section(url,tail,size-1,size))) as archive:
        index={i.filename:i for i in archive.infolist()}
    digests={}

    def member(name):
        z=index[name]
        start=tail+z.header_offset
        blob=section(url,start,start+30+len(name.encode())+1024+z.compress_size-1,size)
        assert blob[:4]==b"PK\x03\x04" and z.compress_type==8
        namesize,extra=struct.unpack_from("<HH",blob,26)
        assert blob[30:30+namesize].decode().replace("\\","/")==name
        off=30+namesize+extra
        data=zlib.decompress(blob[off:off+z.compress_size],-15)
        assert len(data)==z.file_size and zlib.crc32(data)==z.CRC
        digests[name]=sha256(data).hexdigest()
        return data

    manifest=member("manifest_sha256.txt").decode("utf-8-sig")
    def table(name):
        data=member(name)
        matching=[s for s in manifest.splitlines() if s.split() and s.split()[-1].replace("\\","/").lstrip("*")==name]
        assert len(matching)==1 and digests[name]==matching[0].split()[0]
        return list(csv.DictReader(StringIO(data.decode("utf-8-sig"))))

    subjects=table("data/subjects.csv")
    events=table("data/events.csv")
    return subjects, events, source["sha256_hash"], len(index), digests


def inspect():
    subjects, events, archive_hash, index_entries, digests = load_tables()
    identity={s["subject_id"]:s["cohort"] for s in subjects}
    assert len(identity)==len(subjects)==1293 and len(events)==210196
    classes=defaultdict(Counter)
    respiratory_ids=defaultdict(set)
    raw_types=defaultdict(Counter)
    provenance=defaultdict(set)
    counts=Counter(identity.values())
    for e in events:
        sid=e["subject_id"]
        group=identity[sid]
        classes[group][e["event_class"]]+=1
        if e["event_class"]=="respiratory":
            respiratory_ids[group].add(sid)
            raw_types[group][e["event_type_raw"]]+=1
            provenance[group].add(e["provenance"])
    return dict(source="https://doi.org/10.17632/tcsh9j9wgf.2",listed_archive_sha256=archive_hash,
        complete_archive_downloaded=False,index_entries=index_entries,member_sha256=digests,subjects=len(subjects),events=len(events),
        cohorts={g:dict(subjects=n,event_classes=dict(classes[g]),subjects_with_respiratory_events=len(respiratory_ids[g]),
            raw_types_of_respiratory_events=dict(raw_types[g]),distinct_respiratory_provenance_strings=len(provenance[g])) for g,n in sorted(counts.items())})


if __name__=="__main__":
    result=inspect()
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8",newline="\n")
    print([(g,c["subjects_with_respiratory_events"]) for g,c in result["cohorts"].items()])

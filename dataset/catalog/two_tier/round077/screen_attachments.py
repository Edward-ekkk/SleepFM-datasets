"""Enumerate supplementary files in the official open PMC bucket, then inspect ZIP directories."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5,sha256
from io import BytesIO
import json
from pathlib import Path,PurePosixPath
import re
from urllib.parse import quote
from xml.etree import ElementTree as ET
from zipfile import ZipFile,BadZipFile

import requests

HERE=Path(__file__).resolve().parent
ROOT="https://pmc-oa-opendata.s3.amazonaws.com/"
EXCLUDE={".jpg",".jpeg",".png",".gif",".svg",".tif",".tiff",".webp",".eps"}
SIGNAL={".edf",".bdf",".hea",".dat",".mat",".rml",".annot",".atr",".hdf5",".h5",".npy",".npz",".wfdb",".abf",".acq",".bdf+",".edf+"}
NUMERIC={".csv",".tsv",".xls",".xlsx",".sav",".dta",".txt",".csv.gz"}
LIMIT=8*1024*1024


def members(url,size,etag):
    if size<=LIMIT:
        r=requests.get(url,timeout=(10,24));r.raise_for_status()
        body=r.content
        if len(body)!=size or (re.fullmatch("[0-9a-f]{32}",etag) and md5(body).hexdigest()!=etag):
            raise ValueError("ZIP size or repository checksum differs")
        mode="full_archive"
        digest=sha256(body).hexdigest()
    else:
        start=max(0,size-1024*1024)
        r=requests.get(url,headers={"Range":f"bytes={start}-{size-1}"},stream=True,timeout=(10,24))
        with r:
            r.raise_for_status()
            if r.status_code!=206 or r.headers.get("Content-Range")!=f"bytes {start}-{size-1}/{size}":
                return dict(mode="repository_range_unavailable")
            body=r.content
        if len(body)!=size-start:raise ValueError("Unexpected central-directory response")
        mode="zip_directory_only"
        digest=None
    try:
        with ZipFile(BytesIO(body)) as z:
            files=[f.filename for f in z.infolist() if not f.is_dir()]
            if mode=="full_archive" and sum(f.file_size for f in z.infolist())<=32*1024*1024 and z.testzip() is not None:
                raise ValueError("ZIP CRC failure")
    except BadZipFile:
        return dict(mode="directory_unreadable",full_sha256=digest)
    ext=Counter(PurePosixPath(n).suffix.lower() for n in files)
    return dict(mode=mode,full_sha256=digest,members=len(files),extensions=dict(sorted(ext.items())),
                waveform_or_annotation_like=sorted(SIGNAL.intersection(ext)),tables_or_text=sorted(NUMERIC.intersection(ext)))


def screen(pmc):
    result=dict(pmcid=pmc,status="listing_pending",files=[])
    try:
        r=requests.get(ROOT,params={"prefix":pmc+".","list-type":"2"},timeout=(8,20));r.raise_for_status()
        root=ET.fromstring(r.content)
        if root.findtext("{*}IsTruncated")!="false":raise ValueError("Truncated repository list")
        objects=[]
        for o in root.findall("{*}Contents"):
            key=o.findtext("{*}Key")
            match=re.fullmatch(rf"({pmc}\.(\d+))/([^/]+)",key)
            if match:objects.append((int(match[2]),match[1],match[3],int(o.findtext("{*}Size")),o.findtext("{*}ETag").strip('"')))
        if not objects:
            result["status"]="no_repository_listing"
            return result
        latest=max(v[0] for v in objects)
        result.update(status="listed",version=latest)
        for ver,prefix,name,size,etag in objects:
            ext=PurePosixPath(name).suffix.lower()
            if ver!=latest or name.startswith(prefix+".") or ext in EXCLUDE:continue
            url=ROOT+quote(prefix+"/"+name)
            item=dict(name=name,url=url,bytes=size,etag=etag,suffix=ext)
            if ext==".zip":
                try:item["zip"]=members(url,size,etag)
                except (ValueError,requests.RequestException) as e:item["zip"]=dict(mode="deferred",reason=type(e).__name__)
            result["files"].append(item)
    except (ValueError,requests.RequestException,ET.ParseError) as e:
        result.update(status="deferred",reason=type(e).__name__)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    initial=json.loads((HERE.parent/"round075/literature_search.json").read_bytes())["first_page"]
    other=json.loads((HERE.parent/"round076/literature_queue.json").read_bytes())["queue"]
    keys=list(dict.fromkeys(r["pmcid"] for r in initial+other))
    done=set()
    if args.output.exists():
        done={json.loads(line)["pmcid"] for line in args.output.read_text(encoding="utf8").splitlines()}
    with args.output.open("a",encoding="utf8",newline="\n") as f,ThreadPoolExecutor(2) as pool:
        for record in pool.map(screen,[key for key in keys if key not in done]):
            f.write(json.dumps(record,ensure_ascii=False)+"\n");f.flush()
    print("Examined",len(keys),"paper identifiers")


if __name__=="__main__":
    main()

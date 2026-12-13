"""Collect actual repository links and data DOIs in open PMC manuscripts and data citations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import quote,urlsplit
from xml.etree import ElementTree as ET

import requests

ROOT="https://pmc-oa-opendata.s3.amazonaws.com/"
DATA_DOI=re.compile(r"10\.(?:5061|5281|6084|17632|17605|18112|7910|5255|11922|57760|21227|13026|3886|4121|12751|15468|7265|17026|18710|5283)/[-\w./():]+",re.I)
DOMAINS=("zenodo.org","figshare.com","osf.io","datadryad.org","github.com","sleepdata.org","dataverse.org","dataverse.harvard.edu","data.mendeley.com","openneuro.org","physionet.org","synapse.org","scidb.cn","science-data.cn")
URL=re.compile(r"https?://[^\s<>\"']+",re.I)
HERE=Path(__file__).resolve().parent


def extract(xml):
    root=ET.fromstring(xml)
    dois=set()
    urls=set()
    for node in root.iter():
        if node.tag not in ("p","ext-link","uri","object-id","pub-id","related-object","data-title","source","article-id","supplementary-material"):
            continue
        value=" ".join(node.itertext())+" "+node.get("{http://www.w3.org/1999/xlink}href","")
        for m in DATA_DOI.finditer(value):
            dois.add(m.group().rstrip(".,;:)").lower())
        for m in URL.finditer(value):
            addr=m.group().rstrip("],.:;)")
            try:
                host=(urlsplit(addr).hostname or "").lower()
            except ValueError:
                continue
            if any(host==d or host.endswith("."+d) for d in DOMAINS):
                urls.add(addr)
    return sorted(dois),sorted(urls)


def check(row):
    pmc=row["pmcid"]
    try:
        response=requests.get(ROOT,params={"list-type":"2","prefix":pmc+"."},timeout=(8,15))
        response.raise_for_status()
        listed=ET.fromstring(response.content)
        pattern=re.compile(rf"({pmc}\.(\d+))/\1\.xml")
        matches=[(int(m[2]),s) for key in listed.findall(".//{*}Contents/{*}Key")
                 if (s:=key.text) and (m:=pattern.fullmatch(s))]
        if not matches:
            return dict(pmcid=pmc,status="no_xml_in_open_bucket")
        url=ROOT+quote(max(matches)[1])
        response=requests.get(url,timeout=(8,25))
        response.raise_for_status()
        body=response.content
        dois,urls=extract(body)
        return dict(pmcid=pmc,status="read",source=url,sha256=sha256(body).hexdigest(),data_dois=dois,links=urls)
    except (requests.RequestException,ET.ParseError) as error:
        return dict(pmcid=pmc,status="deferred",reason=type(error).__name__)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--queue",type=Path,default=HERE/"literature_queue.json")
    p.add_argument("--first-page",type=Path,default=HERE.parent/"round075/literature_search.json")
    args=p.parse_args()
    rows=json.loads(args.first_page.read_bytes())["first_page"]+json.loads(args.queue.read_bytes())["queue"]
    saved={}
    if args.output.exists():
        saved={i["pmcid"]:i for i in map(json.loads,args.output.read_text(encoding="utf8").splitlines())}
    todo=[row for row in rows if row["pmcid"] not in saved]
    with args.output.open("a",encoding="utf8",newline="\n") as stream, ThreadPoolExecutor(2) as pool:
        for result in pool.map(check,todo):
            stream.write(json.dumps(result,ensure_ascii=False)+"\n");stream.flush()
    print("Checkpointed",len(saved)+len(todo),"paper identifiers")


if __name__=="__main__":
    main()

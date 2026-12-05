"""Trace the two primary studies' public dataset registrations and article supplements."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"recheck"))
from trace_deposits import EP,fetch,datasets


def inspect(ref):
    pmid,doi=ref
    url=EP+"/search?"+urlencode(dict(query="EXT_ID:"+pmid+" AND SRC:MED",format="json",resultType="core"))
    raw=fetch(url)
    entry=json.loads(raw)["resultList"]["result"][0]
    assert entry["id"]==pmid and entry.get("doi","").strip().lower()==doi
    out=dict(doi=doi,pmid=pmid,metadata_url=url,metadata_sha256=sha256(raw).hexdigest(),
             title=entry["title"],europe_pmc_labelled_supplements=entry.get("hasSuppl"),pmcid=entry.get("pmcid"),
             datacite_related_datasets=datasets('relatedIdentifiers.relatedIdentifier:"'+doi+'"'))
    url="https://api.crossref.org/works/"+doi
    try:
        cr=json.loads(fetch(url))["message"]
        assert cr["DOI"].lower()==doi
        out["crossref_relations"]=cr.get("relation",{})
    except HTTPError as e:
        out["crossref_error"]=dict(status=e.code,url=url)
    return out

if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        rows=list(pool.map(inspect,[("17251229","10.1183/09031936.00091206"),("28665698","10.1513/annalsats.201704-318ws")]))
    (HERE/"registries.json").write_bytes((json.dumps(rows,indent=2)+"\n").encode())
    print([(r["doi"],r["datacite_related_datasets"]["count"],r["europe_pmc_labelled_supplements"]) for r in rows])

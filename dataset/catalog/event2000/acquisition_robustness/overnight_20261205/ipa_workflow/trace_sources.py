"""Check the two rescoring studies' DOI registrations and PMC attachment inventories."""
import hashlib
import io
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "recheck"))
from trace_deposits import EP, fetch, lookup


def trace(pmc):
    record = lookup("PMCID:"+pmc)
    deposit = record["datacite_related_datasets"]
    url = EP+"/"+pmc+"/supplementaryFiles"
    out = dict(pmc=pmc, doi=record["doi"], crossref_relations=record["crossref_relations"],
               datacite=deposit, pmc_fulltext="https://pmc.ncbi.nlm.nih.gov/articles/"+pmc+"/",
               epmc_metadata_sha256=record["metadata_sha256"], supplement_endpoint=url)
    try:
        data = fetch(url)
    except HTTPError as exc:
        out["supplement_endpoint_http_status"]=exc.code
        return out
    out["response_sha256"]=hashlib.sha256(data).hexdigest()
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            out["archive_members"]=[dict(file=i.filename,bytes=i.file_size) for i in z.infolist()]
    else:
        root=ET.fromstring(data)
        out["service_response"]=" ".join(" ".join(root.itertext()).split())[:320]
    return out


if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        checked=list(pool.map(trace,["PMC4661335","PMC6287733"]))
    (HERE/"deposits.json").write_bytes((json.dumps(checked,indent=2)+"\n").encode())
    print([(r["doi"],r["datacite"]["count"],len(r.get("archive_members",[])),r.get("service_response")) for r in checked])

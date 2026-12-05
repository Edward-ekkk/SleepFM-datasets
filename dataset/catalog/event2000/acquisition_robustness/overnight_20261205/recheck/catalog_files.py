"""Inspect public archive inventories and flags without fetching clinical recordings."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError
from trace_deposits import HERE,fetch

def check(doi):
    url="https://borealisdata.ca/api/datasets/:persistentId/?"+urlencode({"persistentId":doi})
    try:
        raw=fetch(url);record=json.loads(raw)["data"]["latestVersion"]
    except HTTPError as error:
        return {"doi":doi,"endpoint":url,"anonymous_http_status":error.code,
                "dataset_page":"https://doi.org/"+doi.split(":",1)[1],
                "file_count":None,"metadata_file_counts":{}}
    counts=Counter();sizes=Counter();names=[]
    for f in record["files"]:
        df=f["dataFile"]
        suf=Path(df["filename"]).suffix.lower() or "(none)"
        flag=f.get("restricted",df.get("restricted"))
        group=("restricted" if flag is True else "public" if flag is False else "unspecified")+"/"+suf
        counts[group]+=1;sizes[group]+=df.get("filesize",0)
        if flag is False and len(names)<12:names.append(df["filename"])
    return {"doi":doi,"endpoint":url,"response_sha256":hashlib.sha256(raw).hexdigest(),"version":record.get("versionNumber"),
            "file_count":len(record["files"]),"metadata_file_counts":dict(counts),"bytes_by_group":dict(sizes),
            "public_filename_examples":names,"dataset_page":"https://doi.org/"+doi.split(":",1)[1]}

if __name__=="__main__":
    data=json.loads((HERE/"alternate_trace.private.json").read_bytes())
    ids=sorted({row["doi"] for q in data["datasets"] if q["provider"]=="Borealis" for row in q["returned"]})
    with ThreadPoolExecutor(4) as pool: rows=list(pool.map(check,ids))
    (HERE/"borealis_inventory.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    print([(x["doi"],x["metadata_file_counts"]) for x in rows])

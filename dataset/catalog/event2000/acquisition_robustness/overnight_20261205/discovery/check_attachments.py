"""Inspect exact file manifests for deposits whose metadata suggested a PSG waveform release."""
import concurrent.futures
import json
from pathlib import Path
from search_primary import HERE,fetch


def check_entry(entry):
    endpoint="https://api.figshare.com/v2/articles/"+str(entry)
    http,digest,data=fetch(endpoint)
    return {"id":entry,"http":http,"url":endpoint,"body_sha256":digest,"doi":data.get("doi"),"title":data.get("title"),
            "files":[{k:f.get(k) for k in ["id","name","size","computed_md5","downloadUrl"]} for f in data.get("files",[])],
            "links":data.get("references"),"description":data.get("description","")[:2400],"error":data.get("error")}


if __name__=="__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        results=list(executor.map(check_entry,[5125816,3095929,29346515]))
    (HERE/"figshare_attachments.json").write_bytes((json.dumps(results,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    for r in results: print(r["id"],r["http"],r["title"],[(f["name"],f["size"]) for f in r["files"]],r["links"])

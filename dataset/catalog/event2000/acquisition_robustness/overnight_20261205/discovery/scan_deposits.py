"""Broaden hardware-specific search using repository-native public metadata search, preserving exact queries and failures."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import urllib.error

from search_primary import HERE,WORK,url,compact


def fetch(spec):
    source,key,endpoint,payload=spec
    data=json.dumps(payload).encode() if payload is not None else None
    req=urllib.request.Request(endpoint,data=data,headers={"User-Agent":"Public sleep research metadata/1.0","Content-Type":"application/json","Accept":"application/json"})
    out={"source":source,"query":key,"endpoint":endpoint,"payload":payload}
    try:
        with urllib.request.urlopen(req,timeout=19) as resp:
            body=resp.read(16000001)
            if len(body)>16000000:raise ValueError("metadata cap")
            out.update(http=resp.status,body_sha256=hashlib.sha256(body).hexdigest())
        a=json.loads(body)
        if source=="figshare":
            out.update(returned=len(a),rows=[{"doi":r.get("doi"),"id":r["id"],"title":r["title"],"url":r.get("url_public_html",r.get("url"))} for r in a])
        else:
            out.update(compact(source,a))
    except urllib.error.HTTPError as e:
        out.update(http=e.code,error=e.read(2048).decode("utf8","replace"))
    except Exception as e:
        out.update(error=str(e))
    return out


def main():
    checks=[]
    for q in ["thermistor","nasal pressure","nasal cannula polysomnography","respiratory scored sleep apnea"]:
        checks.append(("figshare",q,"https://api.figshare.com/v2/articles/search",{"search_for":q,"item_type":3,"page_size":75,"page":1}))
    dquery=["titles.title:(polysomnography OR polysomnographic) AND (apnea OR airflow OR respiration)","descriptions.description:(polysomnography AND thermistor)",
            "descriptions.description:(polysomnography AND \"nasal pressure\")","titles.title:(polissonografia OR poligrafía OR polysomnographie) AND (apnea OR apnée OR respiratorio)"]
    for q in dquery:
        checks.append(("datacite",q,url("https://api.datacite.org/dois",{"query":q,"resource-type-id":"dataset","page[size]":100}),None))
    for q in ['("nasal pressure" AND thermistor)','TuCASA AND polysomnography','polysomnography AND (airflow OR respiratory)']:
        checks.append(("zenodo",q,url("https://zenodo.org/api/records",{"q":q,"size":20}),None))
    for q in ['polysomnography AND apnea','nasal pressure sleep','polysomnography AND respiratory']:
        checks.append(("dataverse",q,url("https://dataverse.harvard.edu/api/search",{"q":q,"type":"dataset","per_page":50}),None))
    base=[json.loads(s) for s in WORK.read_text(encoding="utf8").splitlines() if s.strip()]
    text=[(r["work_id"],r["title"].casefold(),json.dumps(r,ensure_ascii=False).casefold()) for r in base]
    outfile=HERE/"direct_deposits.json"
    existing={(q["source"],q["query"]):q for q in json.loads(outfile.read_bytes())["requests"] if q.get("http")==200 and "error" not in q} if outfile.exists() else {}
    def cached(spec):
        return existing.get((spec[0],spec[1])) or fetch(spec)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool: outcomes=list(pool.map(cached,checks))
    for q in outcomes:
        for r in q.get("rows",[]):
            t=re.sub(r"\W","",r["title"].lower());doi=(r.get("doi") or "").casefold().removeprefix("doi:")
            r["baseline_hits"]=[rid for rid,title,s in text if (doi and doi in s) or (len(t)>12 and t==re.sub(r"\W","",title))]
    result={"date_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"baseline_sha256":hashlib.sha256(WORK.read_bytes()).hexdigest(),
            "worklist_rows":len(base),"requests":outcomes}
    outfile.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    for q in outcomes: print(q["source"],q["query"],q.get("http"),q.get("returned"),str(q.get("error",""))[:220])


if __name__=="__main__":
    main()

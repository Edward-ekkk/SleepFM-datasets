"""Directed registry pass for independently scored paired airflow releases. Public metadata only."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]/"outputs/dataset_acquisition_20261129/SleepFM-datasets/dataset/catalog/event2000/worklist.jsonl"
CANDIDATES={
    "norman_nyu_1997":("10.1093/sleep/20.12.1175","Detection of respiratory events during NPSG: nasal cannula/pressure sensor versus thermistor","Norman","NYU"),
    "teichtahl_western_2003":("10.1016/s1389-9457(03)00106-0","Scoring polysomnography respiratory events: the utility of nasal pressure and oro-nasal thermal sensor recordings","Teichtahl","Western Hospital"),
    "budhiraja_tucasa_2005":("10.1093/sleep/28.9.1117","Comparison of nasal pressure transducer and thermistor for detection of respiratory events during polysomnography in children","Budhiraja","TuCASA"),
    "thornton_adelaide_2012":("10.5665/sleep.1710","AASM criteria for scoring respiratory events: interaction between apnea sensor and hypopnea definition","Thornton","Adelaide"),
    "kryger_pvdf_2013":("10.1007/s11325-013-0832-5","The use of combined thermal/pressure polyvinylidene fluoride film airflow sensor in polysomnography","Kryger","PVDF"),
}
QUERIES={
    "paired_airflow":'("nasal pressure" AND thermistor)',
    "paired_rescore":'("airflow" AND ("polysomnogram" OR "polysomnography") AND ("inter-scorer" OR "interrater" OR "respiratory scoring"))',
    "tucasa":'("TuCASA" OR "Tucson Children’s Assessment of Sleep Apnea")',
    "institutional_articles":'("Thornton" OR "Teichtahl" OR "Budhiraja" OR "Kryger" OR "Norman") AND (thermistor OR "nasal pressure")',
}

def url(host,fields):
    return host+"?"+urllib.parse.urlencode(fields)


def fetch(endpoint):
    try:
        req=urllib.request.Request(endpoint,headers={"User-Agent":"Sleep research public metadata check/1.0","Accept":"application/json"})
        with urllib.request.urlopen(req,timeout=22) as resp:
            data=resp.read(12000001)
            if len(data)>12000000:raise ValueError("API response larger than requested compact page")
            return resp.status,hashlib.sha256(data).hexdigest(),json.loads(data)
    except Exception as e:
        return getattr(e,"code",None),None,{"error":str(e)}


def compact(source,data):
    if "error" in data:return data
    if source=="crossref":
        d=data["message"]
        return {"doi":d.get("DOI"),"title":d.get("title"),"type":d.get("type"),"relation":d.get("relation"),"resource":d.get("resource"),"links":d.get("link")}
    if source=="datacite":
        rows=[]
        for entry in data["data"]:
            d=entry["attributes"]
            rows.append(dict(doi=d["doi"],title=d["titles"][0]["title"],url=d["url"],type=d["types"].get("resourceTypeGeneral"),
                repositories=d.get("publisher"),descriptions=[x["description"][:1200] for x in d.get("descriptions",[])][:2],
                related=[v for v in d.get("relatedIdentifiers",[]) if v.get("relationType") in ["IsSupplementTo","IsSupplementedBy","IsDerivedFrom","IsSourceOf","IsVersionOf","IsNewVersionOf"]],
                files=d.get("contentUrl")))
        return {"total":data["meta"].get("total"),"returned":len(rows),"next":data.get("links",{}).get("next"),"rows":rows}
    if source=="zenodo":
        d=data.get("hits",{})
        rows=[dict(id=r["id"],title=r["metadata"].get("title"),doi=r.get("doi"),url=r["links"]["self_html"],
            file_names=[f["key"] for f in r.get("files",[])][:20]) for r in d.get("hits",[])]
        return {"total":d.get("total"),"returned":len(rows),"rows":rows,"next":data.get("links",{}).get("next")}
    if source=="dataverse":
        d=data["data"]
        return {"total":d["total_count"],"returned":len(d["items"]),"rows":[dict(title=r.get("name"),url=r.get("url"),doi=r.get("global_id"),type=r.get("type")) for r in d["items"]]}
    if source=="osf":
        return {"total":data.get("links",{}).get("meta",{}).get("total"),"returned":len(data.get("data",[])),
                "rows":[{"id":d["id"],"title":d["attributes"]["title"],"url":d.get("links",{}).get("html")} for d in data.get("data",[])],"next":data.get("links",{}).get("next")}


def run():
    ledger=[]
    for key,(doi,title,author,site) in CANDIDATES.items():
        ledger.append((key,"crossref", "https://api.crossref.org/works/"+urllib.parse.quote(doi,safe="/")))
        ledger.append((key,"datacite",url("https://api.datacite.org/dois",{"query":'relatedIdentifiers.relatedIdentifier:"'+doi+'"',"resource-type-id":"dataset","page[size]":25})))
    for key,query in QUERIES.items():
        ledger.append((key,"datacite",url("https://api.datacite.org/dois",{"query":query,"resource-type-id":"dataset","page[size]":50})))
    for key,query in [("airflow_pair",'"nasal pressure" AND thermistor'),("tucasa",'"TuCASA" AND polysomnography')]:
        ledger.append((key,"zenodo",url("https://zenodo.org/api/records",{"q":query,"size":35})))
        ledger.append((key,"dataverse",url("https://dataverse.harvard.edu/api/search",{"q":query,"type":"dataset","per_page":35})))
    for search in ["nasal pressure","TuCASA","oronasal thermal"]:
        ledger.append((search,"osf",url("https://api.osf.io/v2/nodes/",{"filter[title][icontains]":search,"page[size]":30})))
    rows=[json.loads(s) for s in WORK.read_text(encoding="utf8").splitlines() if s.strip()]
    def clean(s):return " ".join(re.findall(r"[a-z0-9]+",s.lower()))
    dedup={}
    for key,(doi,title,author,site) in CANDIDATES.items():
        exact=[r["work_id"] for r in rows if doi in json.dumps(r,ensure_ascii=False).lower() or clean(title) in clean(r["title"])]
        possible=[{"id":r["work_id"],"title":r["title"]} for r in rows if clean(author) in clean(r["title"]).split() or
             ("tucasa" in clean(r["title"]) if key=="budhiraja_tucasa_2005" else False)]
        dedup[key]={"paper_doi":doi,"title":title,"worklist_doi_or_title_matches":exact,"title_author_or_cohort_alias_matches":possible}
    def task(item):
        key,source,endpoint=item
        status,digest,data=fetch(endpoint)
        try:research=compact(source,data)
        except Exception as e:research={"parse_error":str(e)}
        return {"key":key,"source":source,"url":endpoint,"http_status":status,"body_sha256":digest,"response":research}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        records=list(pool.map(task,ledger))
    result=dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),canonical_worklist_sha256=hashlib.sha256(WORK.read_bytes()).hexdigest(),
        canonical_row_count=len(rows),dedup=dedup,checks=records)
    (HERE/"registry_results.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
    for r in records:print(r["key"],r["source"],r["http_status"],r["response"].get("total",r["response"].get("error","")),flush=True)


if __name__=="__main__":
    run()

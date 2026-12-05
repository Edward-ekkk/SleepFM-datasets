"""Search hosted records and verify that the dataset-index search finds a known release."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from urllib.parse import urlencode
from trace_deposits import HERE, datasets, fetch, lookup

def dataverse(term):
    url="https://borealisdata.ca/api/search?"+urlencode({"q":term,"type":"dataset","per_page":40})
    raw=fetch(url);d=json.loads(raw)["data"]
    return {"query":term,"url":url,"count":d["total_count"],"sha256":hashlib.sha256(raw).hexdigest(),
            "returned":[{"doi":i.get("global_id"),"title":i.get("name"),"url":i.get("url")} for i in d["items"]]}

def query(spec):
    provider,term=spec
    try:return {"provider":provider,**(dataverse(term) if provider=="Borealis" else datasets(term))}
    except Exception as e:return {"provider":provider,"query":term,"error":repr(e)}

if __name__=="__main__":
    terms=[("DataCite",s) for s in ('"APSAA"','(polysomnography OR polysomnogram) AND (thermistor OR thermocouple)',
            '"nasal pressure" AND ("thermal" OR "pneumotachograph")','"nasal pressure recording in the diagnosis of sleep apnoea hypopnoea syndrome"')]
    terms.extend(("Borealis",s) for s in ['polysomnography','"nasal pressure"','"sleep apnea" AND thermistor','"sommeil" AND thermistance'])
    terms2=['DOI:"10.1136/thx.54.6.506"','PMCID:PMC6374099','DOI:"10.1378/chest.128.3.1331"','PMCID:PMC3041626']
    with ThreadPoolExecutor(5) as pool:
        traces=list(pool.map(query,terms))
        studies=list(pool.map(lookup,terms2))
    (HERE/"alternate_trace.private.json").write_text(json.dumps({"datasets":traces,"papers":studies},indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    for x in traces:print(x["provider"],x["query"],x.get("count"),x.get("error"))
    for x in studies:print(x.get("doi"),x.get("datacite_related_datasets",{}).get("count"))

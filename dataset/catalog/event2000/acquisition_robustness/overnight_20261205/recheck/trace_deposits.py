"""Search deposited datasets linked to selected respiratory-sensor comparison papers."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from time import sleep

HERE=Path(__file__).resolve().parent
EP="https://www.ebi.ac.uk/europepmc/webservices/rest"
DC="https://api.datacite.org/dois"
papers=["EXT_ID:9493929","EXT_ID:23716021","EXT_ID:12153976","PMCID:PMC7954046",
        "PMCID:PMC4702196","PMCID:PMC13396759",'DOI:"10.1016/S1389-9457(03)00106-0"',
        'TITLE_ABS:"AASM criteria for scoring respiratory events: interaction between apnea sensor and hypopnea definition"']

def fetch(url):
    for i in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"SleepFM-metadata-audit/1.0"}),timeout=40) as response:
                return response.read()
        except Exception:
            if i==2:raise
            sleep(2**i)

def datasets(term):
    endpoint=DC+"?"+urlencode({"query":term,"resource-type-id":"dataset","page[size]":"45"})
    raw=fetch(endpoint);d=json.loads(raw)
    return {"query":term,"url":endpoint,"sha256":sha256(raw).hexdigest(),"count":d["meta"]["total"],
            "returned":[{"doi":item["id"],"title":item["attributes"]["titles"][0]["title"],"url":item["attributes"]["url"]} for item in d["data"]]}

def lookup(term):
    endpoint=EP+"/search?"+urlencode({"query":term,"format":"json","resultType":"core","pageSize":2})
    b=fetch(endpoint);meta=json.loads(b)
    if meta["hitCount"]!=1:return {"term":term,"status":"LOOKUP_UNRESOLVED","hits":meta["hitCount"]}
    paper=meta["resultList"]["result"][0];doi=paper["doi"]
    item={"term":term,"doi":doi,"title":paper["title"],"pmcid":paper.get("pmcid"),
          "source_url":"https://doi.org/"+doi,"metadata_sha256":sha256(b).hexdigest(),
          "mentions_third_party_data":paper.get("hasData"),"availability_sections":[],"labelled_supplements":[]}
    if paper.get("pmcid") and paper.get("isOpenAccess")=="Y":
        try:
            raw=fetch(EP+"/"+paper["pmcid"]+"/fullTextXML")
            article=ET.fromstring(raw);item["xml_sha256"]=sha256(raw).hexdigest()
            for sec in article.iter("sec"):
                name=" ".join(sec.findtext("title",default="").split()).lower()
                if "availability" in name or "data sharing" in name:
                    item["availability_sections"].append(" ".join(" ".join(e.itertext()).strip() for e in sec.findall("p"))[:1200])
            for tag in article.iter():
                if tag.tag in ("supplementary-material","media"):
                    item["labelled_supplements"].append({"name":tag.get("id"),"href":tag.get("{http://www.w3.org/1999/xlink}href"),"label":tag.findtext("label")})
        except Exception as e:item["xml_status"]=type(e).__name__
    cross=json.loads(fetch("https://api.crossref.org/works/"+quote(doi,safe="")))["message"]
    item["crossref_relations"]=cross.get("relation",{})
    item["datacite_related_datasets"]=datasets('relatedIdentifiers.relatedIdentifier:"'+doi+'"')
    return item

def main():
    with ThreadPoolExecutor(4) as pool: reviews=list(pool.map(lookup,papers))
    terms=['(titles.title:(polysomnography OR polysomnographic OR "sleep apnea") AND (descriptions.description:thermistor OR descriptions.description:thermocouple))',
           '(descriptions.description:"nasal pressure" AND descriptions.description:thermistor)',
           '(titles.title:pneumotachograph AND (descriptions.description:apnea OR descriptions.description:hypopnea))']
    with ThreadPoolExecutor(3) as pool: repos=list(pool.map(datasets,terms))
    out={"paper_checks":reviews,"direct_repository_searches":repos}
    (HERE/"deposit_trace.private.json").write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    for r in reviews:print(r.get("doi"),r.get("datacite_related_datasets",{}).get("count"),r.get("availability_sections",[])[:1])
    for r in repos:print("repository hits",r["count"],len(r["returned"]))
if __name__=="__main__":main()

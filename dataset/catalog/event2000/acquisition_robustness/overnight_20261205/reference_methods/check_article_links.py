"""Check publisher and registry associations for the Japanese three-view scoring study."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen


DOI = "10.5631/jibirinsuppl.129.60"
JSTAGE = "https://www.jstage.jst.go.jp/article/jibirinsuppl/129/0/129_0_60/_article/-char/en"
QUERIES = {
    "crossref": "https://api.crossref.org/works/" + DOI,
    "datacite_related": "https://api.datacite.org/dois?" + urlencode({
        "query": f'relatedIdentifiers.relatedIdentifier:"{DOI}" AND types.resourceTypeGeneral:Dataset', "page[size]": 5}),
    "datacite_title": "https://api.datacite.org/dois?" + urlencode({
        "query": 'titles.title:"Detection of Respiratory Events during Polysomnography" AND types.resourceTypeGeneral:Dataset',
        "page[size]": 5}),
    "jstage_article": JSTAGE
}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(urljoin(JSTAGE, href))


def fetch(item):
    name, url = item
    safe = {"url": url}
    try:
        req = Request(url, headers={"User-Agent": "SleepFM-public-data-verification/1.0"})
        with urlopen(req, timeout=12) as r:
            data = r.read()
            safe["http_status"] = r.status
        if name == "crossref":
            row = json.loads(data)["message"]
            safe.update(registered_type=row["type"], relations=row.get("relation", {}), links=row.get("link", []))
        elif name.startswith("datacite"):
            row = json.loads(data)
            safe.update(total=row["meta"]["total"], first_ids=[r["id"] for r in row["data"]])
        else:
            page = Links()
            page.feed(data.decode("utf-8", "replace"))
            safe["paper_pdf_links"] = sorted({s for s in page.hrefs if "129_0_60/_pdf" in s})
            safe["supplement_or_dataset_action_links"] = sorted({s for s in page.hrefs
                if "129_0_60/_supplement" in s or any(t in s.lower() for t in ["zenodo.org", "figshare.com",
                "dataverse.", "osf.io", "physionet.org", "dryad.", ".edf", ".rml", ".zip"])})
    except Exception as e:
        safe["request_error"] = type(e).__name__ + ": " + str(e)
    return name, safe


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = dict(pool.map(fetch, QUERIES.items()))
    Path("itasaka_access.json").write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps(result))

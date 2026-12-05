"""Inventory publisher-listed supplements, EPMC archives and registered datasets for two effort-reference papers."""
from pathlib import Path
import sys,json,io,zipfile,re
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from xml.etree import ElementTree as ET
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"recheck"))
from trace_deposits import lookup,fetch,EP

def check(term):
    r=lookup("PMCID:"+term);xml=fetch(EP+"/"+term+"/fullTextXML")
    root=ET.fromstring(xml); attr="{http://www.w3.org/1999/xlink}href"
    r["article_data_statements"]=[]
    for sec in root.iter("sec"):
        title=sec.findtext("title","").lower()
        if "data availability" in title or "data sharing" in title:
            r["article_data_statements"].extend(" ".join(p.itertext()).strip() for p in sec.findall("p"))
    links=set()
    for e in root.iter():
        ref=e.get(attr,"")
        if ref and (e.tag in ("media","supplementary-material") or any(k in ref.lower() for k in ("supplementary-material","supp_file","supplementary-materials","article/download","dovepress.com/get_supplementary","figshare","zenodo","osf.io"))):
            links.add(ref)
    r["publisher_supplement_links"]=sorted(links)
    url=EP+"/"+term+"/supplementaryFiles";r["archive_url"]=url
    data=fetch(url);r["archive_sha256"]=sha256(data).hexdigest();r["archive_bytes"]=len(data)
    inventory=[]
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for obj in z.infolist():
                ext=Path(obj.filename).suffix.lower();extra={}
                if ext in (".docx",".xlsx",".pdf"):
                    b=z.read(obj);extra["sha256"]=sha256(b).hexdigest()
                    if ext in (".docx",".xlsx"):
                        with zipfile.ZipFile(io.BytesIO(b)) as pkg:
                            extra["embedded_file_members"]=[n for n in pkg.namelist() if "/embeddings/" in n or "/worksheets/" in n]
                            if ext==".docx":
                                doc=ET.fromstring(pkg.read("word/document.xml"));extra["short_headings"]=[]
                                for p in doc.findall(".//{*}p"):
                                    s="".join(t.text or "" for t in p.findall(".//{*}t")).strip()
                                    if s.lower().startswith(("e-table","e-figure","supplementary","appendix","table s","figure s")):
                                        extra["short_headings"].append(s[:115])
                                extra["table_count"]=len(doc.findall(".//{*}tbl"))
                    if ext==".pdf":
                        from pypdf import PdfReader
                        pdf=PdfReader(io.BytesIO(b));extra["pages"]=len(pdf.pages)
                        extra["embedded_file_count"]=len(pdf.attachments)
                        extra["table_or_figure_labels"]=[]
                        for page in pdf.pages:
                            for line in (page.extract_text() or "").splitlines():
                                t=line.strip()
                                if t.lower().startswith(("figure","table","e-table","e-figure","supplement")):extra["table_or_figure_labels"].append(t[:100])
                inventory.append(dict(name=obj.filename,size=obj.file_size,**extra))
    else:r["archive_non_zip"]=data[:240].decode("utf8","replace")
    r["archive_members"]=inventory
    return r
def public_metadata(r):
    statements=r.pop("article_data_statements",[])+r.pop("availability_sections",[])
    r["availability_statement_found"]=bool(statements)
    r["statement_explicitly_says_not_public"]=any("not publicly available" in s.lower() for s in statements)
    for item in r["archive_members"]:
        if "table_or_figure_labels" in item:
            names=item.pop("table_or_figure_labels")
            item["table_or_figure_ids"]=[m.group(0).lower() for t in names if (m:=re.match(r"(?:e-)?(?:figure|table)\s*\d+",t,re.I))]
    return r

def publisher_document(archive):
    row=next(r for r in archive if r["pmcid"]=="PMC9013709")
    [url]=[u for u in row["publisher_supplement_links"] if u.endswith("346229.docx")]
    data=fetch(url);ev=dict(publisher_url=url,sha256=sha256(data).hexdigest(),bytes=len(data))
    if not zipfile.is_zipfile(io.BytesIO(data)):raise ValueError("publisher response is not OOXML")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root=ET.fromstring(z.read("word/document.xml"))
        ev["embedded_payload_members"]=[p for p in z.namelist() if "/embeddings/" in p]
        ev["tables"]=[len(tbl.findall("{*}tr")) for tbl in root.findall(".//{*}tbl")]
        ev["image_count"]=sum(v.startswith("word/media/") for v in z.namelist())
        ns={"r":"http://schemas.openxmlformats.org/package/2006/relationships"}
        rel=ET.fromstring(z.read("word/_rels/document.xml.rels"))
        ev["external_http_links"]=[v.get("Target") for v in rel.findall("r:Relationship",ns) if v.get("Target","").startswith(("http://","https://"))]
        ev["table_and_figure_ids"]=[]
        for p in root.findall(".//{*}p"):
            text="".join(t.text or "" for t in p.findall(".//{*}t")).strip()
            m=re.match(r"(?:supplement(?:ary|al)?\s*)?(?:figure|table)\s*S?\d+",text,re.I)
            if m and m.group(0).lower() not in ev["table_and_figure_ids"]:ev["table_and_figure_ids"].append(m.group(0).lower())
    return ev
if __name__=="__main__":
    if "--use-checked-archive" in sys.argv:
        rows=json.loads((HERE/"attachments.json").read_bytes())
    else:
        with ThreadPoolExecutor(2) as pool:rows=list(pool.map(check,["PMC6701450","PMC9013709"]))
    rows=[public_metadata(r) if "article_data_statements" in r else r for r in rows]
    (HERE/"attachments.json").write_bytes((json.dumps(rows,indent=2,ensure_ascii=False)+"\n").encode())
    doc=publisher_document(rows)
    (HERE/"publisher_document.json").write_bytes((json.dumps(doc,indent=2)+"\n").encode())
    print(json.dumps(doc))

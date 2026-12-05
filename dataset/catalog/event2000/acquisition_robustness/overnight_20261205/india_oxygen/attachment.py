"""Inspect the public ATS supplement endpoint with a bounded retry, without redistributing documents."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.error import HTTPError,URLError
from urllib.request import Request,urlopen
import zipfile
from pypdf import PdfReader

HERE=Path(__file__).resolve().parent
NAME="AnnalsATS.201704-318WS_ats_workshop_report_data_supplement.pdf"
URLS=["https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5566295/supplementaryFiles",
      "https://pmc.ncbi.nlm.nih.gov/articles/instance/5566295/bin/"+NAME,
      "https://www.atsjournals.org/doi/suppl/10.1513/AnnalsATS.201704-318WS/suppl_file/"+NAME]


def inspect(url):
    d=dict(url=url)
    try:
        with urlopen(Request(url,headers={"User-Agent":"SleepFM-supplement-audit/1.0"}),timeout=25) as response:
            data=response.read(12*1024*1024+1)
            d.update(status=response.status,content_type=response.headers.get_content_type())
    except (TimeoutError,URLError,OSError) as err:
        d.update(error=type(err).__name__,http_status=err.code if isinstance(err,HTTPError) else None)
        return d
    assert len(data)<=12*1024*1024
    d["response_sha256"]=sha256(data).hexdigest()
    pdfs=[]
    if data.startswith(b"%PDF"):pdfs=[(NAME,data)]
    elif zipfile.is_zipfile(BytesIO(data)):
        with zipfile.ZipFile(BytesIO(data)) as f:
            d["archive_members"]=f.namelist()
            pdfs=[(i.filename,f.read(i)) for i in f.infolist() if i.filename.lower().endswith(".pdf") and i.file_size<=8*1024*1024]
    elif data.lstrip().startswith((b"<?xml",b"<errorBean")):
        d["service_message"]=re.sub(r"<[^>]+>"," ",data.decode("utf8","replace")).strip()[:160]
    d["pdfs"]=[]
    for name,b in pdfs:
        pdf=PdfReader(BytesIO(b))
        t=" ".join(" ".join(p.extract_text() or "" for p in pdf.pages).split()).lower()
        d["pdfs"].append(dict(name=name,bytes=len(b),sha256=sha256(b).hexdigest(),pages=len(pdf.pages),
                             embedded_files=len(pdf.attachments),mentions_challenge="challenge" in t,mentions_breath="breath" in t))
    return d


if __name__=="__main__":
    with ThreadPoolExecutor(3) as pool:reports=list(pool.map(inspect,URLS))
    (HERE/"attachment.json").write_bytes((json.dumps(reports,indent=2)+"\n").encode())
    print([(r.get("status",r.get("error")),r.get("pdfs")) for r in reports])

"""Audit public study documents, dictionary entries, embedded files and registered dataset titles."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from ssl import SSLCertVerificationError
from urllib.error import URLError
from pypdf import PdfReader

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"recheck"))
from trace_deposits import datasets,fetch

PENN="https://www.med.upenn.edu/sleepctr/assets/user-content/documents/Retreat%20Abstracts%20-%20Other/2005%20CSCN%20Retreat%20Abstracts.pdf"
NIDDK="https://repository.niddk.nih.gov/media/studies/look-ahead/Look_AHEAD_Data_Dictionary_V9.pdf"


def parse_pdf(source):
    try:
        payload=fetch(source)
    except URLError as err:
        if source!=NIDDK or not isinstance(err.reason,SSLCertVerificationError):
            raise
        return dict(url=source,byte_audit="Unavailable: local certificate chain verification failed",
                    separately_checked_public_text="PI_SleepQuestionnaire.sas7bdat appears on dictionary page 188; presence of time series elsewhere is unconfirmed.")
    pdf=PdfReader(BytesIO(payload))
    pages=[" ".join((p.extract_text() or "").split()) for p in pdf.pages]
    out=dict(url=source,sha256=sha256(payload).hexdigest(),page_count=len(pages),embedded_files=len(pdf.attachments))
    if source==PENN:
        selected=[(i+1,t.lower()) for i,t in enumerate(pages) if "60 adults" in t.lower() and "thermistor" in t.lower()]
        assert len(selected)==1
        number,text=selected[0]
        compact=re.sub(r"\s+","",text)
        out.update(original_abstract_pdf_page=number,registered_technologist="registeredtechnologist" in compact,
                   blinded_other_airflow="blinded" in compact and "unexaminedairflowsignal" in compact,
                   montage_present=all(k in compact for k in ("nasalpressure","thermistor","pulseoximetry","chestandabdominalmovement")))
        assert all(out[k] for k in ("registered_technologist","blinded_other_airflow","montage_present"))
    else:
        text=" ".join(pages)
        names=sorted(set(re.findall(r"Data Set Name:\s*([\w.]+\.sas7bdat)",text,re.I)))
        out.update(distinct_tabular_names_parsed=len(names),sleep_named_tables=[name for name in names if re.search("sleep|apnea|hypopnea|polysom",name,re.I)],
                   psg_edf_or_binary_timeseries_links=[name for name in pdf.attachments if re.search(r"\.(edf|bdf|rml|hea|dat|h5|npz)$",name,re.I)])
        assert any("sleepquestionnaire" in k.lower() for k in out["sleep_named_tables"])
    return out


if __name__=="__main__":
    with ThreadPoolExecutor(3) as pool:
        assets=list(pool.map(parse_pdf,(PENN,NIDDK)))
        registered=datasets('titles.title:"Sleep AHEAD"')
    parent_url="https://api.datacite.org/dois/10.58020/wr3g-1218"
    body=fetch(parent_url)
    parent=json.loads(body)["data"]["attributes"]
    out=dict(documents=assets,datacite_by_title=registered,
             parent_registration=dict(url=parent_url,response_sha256=sha256(body).hexdigest(),doi=parent["doi"],titles=parent["titles"],landing=parent["url"]),
             scope="Title linkage and official study documents. The parent study uses reviewed requests; the presence of clocked ancillary scoring files in that controlled package is unknown.")
    (HERE/"document_trace.json").write_bytes((json.dumps(out,indent=2)+"\n").encode())
    print(assets,registered["count"])

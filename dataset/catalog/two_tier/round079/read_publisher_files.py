"""Read aggregate fields in the official journal files. Requires openpyxl and requests."""
import argparse
from collections import Counter
from hashlib import md5, sha256
from io import BytesIO, RawIOBase
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import openpyxl
import requests

HERE = Path(__file__).resolve().parent


class PublicRanges(RawIOBase):
    """Seek within a public ZIP with checked byte ranges and a pinned repository ETag."""
    def __init__(self, info):
        self.info = info
        self.pos = 0

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        base = (0, self.pos, self.info["bytes"])[whence]
        if base+offset < 0:
            raise OSError("Cannot seek before start of archive")
        self.pos = base+offset
        return self.pos

    def read(self, n=-1):
        total = self.info["bytes"]
        end = total if n<0 else min(self.pos+n,total)
        if end<=self.pos:
            return b""
        if end-self.pos>12*1024**2:
            raise ValueError("Requested ZIP member exceeds the sample download bound")
        interval = f"{self.pos}-{end-1}"
        headers = {"Range":"bytes="+interval,"Accept-Encoding":"identity","If-Match":'"'+self.info["etag"]+'"'}
        with requests.get(self.info["url"],headers=headers,stream=True,timeout=(10,45)) as r:
            r.raise_for_status()
            if r.status_code!=206 or r.headers.get("Content-Range")!=f"bytes {interval}/{total}":
                raise ValueError("Repository did not return the requested byte range")
            body = r.content
        if len(body)!=end-self.pos:
            raise ValueError("Truncated ZIP range")
        self.pos=end
        return body


def workbook(body):
    return openpyxl.load_workbook(BytesIO(body),data_only=True,read_only=True)


def summarize(id, f):
    if id=="PMC12546746":
        with ZipFile(f) as z:
            scientific=[i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX/")]
            body=z.read("Source Data 1.xlsx")
        w=workbook(body)
        try:
            return dict(outer_scientific_members=[i.filename for i in scientific],
                        first_workbook_sha256=sha256(body).hexdigest(),first_workbook_bytes=len(body),
                        first_workbook_sheets=w.sheetnames)
        finally:w.close()
    if id=="PMC13855187":
        with ZipFile(f) as z:
            doc=ET.fromstring(z.read("word/document.xml"))
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        tables=[]
        for tbl in doc.findall(".//w:tbl",ns):
            tables.append([["".join(e.text or "" for e in cell.findall(".//w:t",ns))
                            for cell in row.findall("w:tc",ns)] for row in tbl.findall("w:tr",ns)])
        tab=next(t for t in tables if t[0][:2]==["Termination position","N events"])
        as_int=lambda s:int(s.split()[0].replace(",",""))
        vals=[dict(period=r[0],events=as_int(r[1]),nadir_in_next_epoch=as_int(r[2])) for r in tab[1:]]
        if sum(v["events"] for v in vals[:-1])!=vals[-1]["events"] or sum(v["nadir_in_next_epoch"] for v in vals[:-1])!=vals[-1]["nadir_in_next_epoch"]:
            raise ValueError("Totals in oxygen timing table do not reconcile")
        return dict(tables=len(tables),oxygen_timing_summary=vals)
    if id=="PMC12354915":
        w=workbook(f.read())
        try:
            sheet=w["Figure 2"].values
            keys=next(sheet)
            items=[dict(zip(keys,row)) for row in sheet]
            retained=[{k:d[k] for k in keys[:7]} for d in items if str(d["Dataset"]).startswith("FDU_HSH")]
            return dict(sheet_count=len(w.sheetnames),FDU_HSH_study_counts=retained)
        finally:w.close()
    if id!="PMC13396759":
        raise ValueError("Unrecognized file")
    with ZipFile(f) as z:
        w=workbook(z.read("source_data.xlsx"))
    try:
        epochs={}
        for name in ("fig5_b","fig5_c","fig5_d","fig5_e"):
            it=w[name].values
            header=next(it)
            if not {"Epoch","AH","RA","Stage","Prediction-RA"}.issubset(header):raise ValueError(header)
            idx=header.index("Epoch")
            indices=[r[idx] for r in it if isinstance(r[idx],int)]
            if indices!=list(range(1,len(indices)+1)):
                raise ValueError("Unordered epochs")
            epochs[name]=len(indices)
        it=w["fig3_b"].values
        if next(it)!=("Duration","Type"):raise ValueError("Unexpected event table")
        by_type=Counter(str(kind) for length,kind in it if isinstance(length,(float,int)) and length>0 and kind is not None)
        return dict(positive_duration_rows_by_type=dict(by_type),positive_duration_rows=sum(by_type.values()),example_figure_epochs=epochs)
    finally:w.close()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    ap.add_argument("--originals",type=Path,help="Optional directory containing publisher originals")
    args=ap.parse_args()
    out={}
    for item in json.loads((HERE/"publisher_inputs.json").read_bytes()):
        pmc=item["pmcid"]
        local=args.originals/item["name"] if args.originals else None
        if pmc=="PMC12546746" and not (local and local.is_file()):
            handle=PublicRanges(item)
        else:
            if local and local.is_file():
                body=local.read_bytes()
            else:
                resp=requests.get(item["url"],timeout=(10,60));resp.raise_for_status();body=resp.content
            if (len(body)!=item["bytes"] or (item.get("sha256") and sha256(body).hexdigest()!=item["sha256"])
                or (len(item["etag"])==32 and md5(body).hexdigest()!=item["etag"])):
                raise ValueError("Publisher file identity differs")
            handle=BytesIO(body)
        with handle:out[pmc]=summarize(pmc,handle)
    args.output.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n",encoding="utf8")


if __name__=="__main__":main()

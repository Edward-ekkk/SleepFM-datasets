"""Summarise two CC BY publisher tables and verify their scope and totals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent
PART=HERE.parents[2]/"partially_compatible"


def table(folder,expected):
    path=folder/"data/published_table.xml"
    provenance=json.loads((folder/"SOURCE_DOWNLOAD.json").read_bytes())
    data=path.read_bytes().replace(b"\r\n",b"\n")
    if sha256(data).hexdigest()!=provenance["table_excerpt_sha256"]:
        raise ValueError("The extracted source table has changed")
    node=ET.fromstring(data)
    if node.findtext("label")!=expected:
        raise ValueError("Unexpected source table")
    return [[" ".join(" ".join(cell.itertext()).split()) for cell in row
             if cell.tag in ("td","th")] for row in node.iter("tr")]


def main(root):
    rows=table(root/"DONGYANG_POLIO_SIMULTANEOUS48","Table 2")
    result=[]
    for i in range(1,len(rows),2):
        definition=rows[i][-4:]
        ahi,n,positive,negative=definition
        hits,misses=(int(cell.split()[0]) for cell in rows[i+1])
        n=int(n)
        if hits+misses!=n or not ahi.startswith("AHI") or "<" not in negative:
            raise ValueError("Unexpected positive/negative comparator totals")
        result.append(dict(reference=ahi,reference_positive=n,comparison=positive,detected=hits,missed=misses))
    if len(result)!=6 or result[0]["reference_positive"]!=result[3]["reference_positive"]:
        raise ValueError("Expected three cutoffs for each of the two same-night comparators")
    rows=table(root/"SINGAPORE_MFOS_PSG10","Table 7")
    h=rows[0]
    if h[1:5]!=["Obstructive apneas (n)","Hypopneas (n)","Central apneas","Mixed apneas"]:
        raise ValueError("Unknown event table columns")
    data=rows[1:]
    if len({r[0] for r in data})!=len(data) or len(data)!=10:
        raise ValueError("Unexpected number of participant summaries")
    ahis=[float(r[-1]) for r in data]
    counts=[sum(int(r[i]) for r in data) for i in range(1,5)]
    return dict(dongyang_comparator_results=result,singapore_patient_rows=len(data),
                singapore_events=dict(zip(h[1:5],counts)),singapore_total_events=sum(counts),
                singapore_ahi_classes=[sum(a<5 for a in ahis),sum(5<=a<15 for a in ahis),
                                        sum(15<=a<30 for a in ahis),sum(a>=30 for a in ahis)],
                timebase_predictions_available=False,event_timestamps_available_in_tables=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--source-folder",type=Path,default=PART)
    args=parser.parse_args()
    args.output.write_text(json.dumps(main(args.source_folder),indent=2)+"\n",encoding="utf8")

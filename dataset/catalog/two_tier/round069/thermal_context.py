"""Check four-lead and scored-stage context for the cohort-wide UCDDB flat intervals."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import numpy as np
from thermal_quality import edf_channels, fetch

def inspect(record,sums):
    rid=record["record"]
    body=fetch(rid+".rec",sums)
    assert sha256(body).hexdigest()==record["source_file_sha256"][rid+".rec"]
    channels,duration,_=edf_channels(body)
    stage_name=rid+"_stage.txt"
    raw=fetch(stage_name,sums)
    stages=[line.strip() for line in raw.decode("ascii").splitlines() if line.strip()]
    if not all(code.isascii() and code.isdigit() for code in stages):
        raise ValueError("Unexpected nonnumeric stage code")
    def summary(a,b):
        return {name:dict(minimum=int(x[a:b].min()),maximum=int(x[a:b].max()),zero_samples=int(np.count_nonzero(x[a:b]==0)),samples=x[a:b].size)
                for name,(x,lo,hi) in channels.items()}
    runs=[]
    for interval in record["flow_constant_runs"]:
        a,b=interval["start_s"],interval["end_s"]
        totals=Counter(stages[i//30] if i//30<len(stages) else "outside_stage_file" for i in range(a,b))
        assert sum(totals.values())==b-a
        runs.append(dict(start_s=a,end_s=b,channel_digital_summary=summary(a,b),stage_seconds=dict(totals),before_30s=summary(a-30,a) if a>=30 else None,
                         after_30s=summary(b,b+30) if b+30<=duration else None))
    return dict(record=rid,stage_file_sha256=sums[stage_name],scored_epochs=len(stages),stage_code_counts=dict(Counter(stages)),edf_duration_s=duration,runs=runs)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cohort_inventory",type=Path);ap.add_argument("output",type=Path)
    a=ap.parse_args()
    inventory=json.loads(a.cohort_inventory.read_bytes())
    manifest=fetch("SHA256SUMS.txt")
    assert sha256(manifest).hexdigest()==inventory["official_checksum_listing_sha256"]
    sums={s.split()[1].lstrip("*"):s.split()[0] for s in manifest.decode().splitlines()}
    flagged=[r for r in inventory["records"] if r["flow_constant_runs"]]
    with ThreadPoolExecutor(3) as p:rows=list(p.map(lambda r:inspect(r,sums),flagged))
    result=dict(records=rows,stage_origin="30-s epochs relative to EDF start, using the existing UCDDB reader convention; no adjustment from wall-clock dates",
        source_inventory=inventory["official_checksum_listing_sha256"],whole_cohort=len(inventory["records"]))
    a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(len(rows),sum(len(r["runs"]) for r in rows))
if __name__=="__main__":
    main()

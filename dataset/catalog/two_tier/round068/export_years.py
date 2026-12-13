"""Summarize dates recorded in three independent publisher exports, without patient-level dates."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json
import re

import libarchive
import requests

API = "https://data.mendeley.com/public-api/datasets/zt4rgyf5yf/files?version=2&folder_id=root"
FILES = {
    "SpO2_txt.rar": "dc8327b190d4c630c5e5fb78dc2d5d0979f20275f4347eed1f7c104f729b1810",
    "Flow Events_txt.rar": "ebdab77439222bc225c3ccb8d36eae65e28e00dceb627d67dbea00abee845850",
    "Sleep profile_txt.rar": "75f977aca12f8f9a3337a28ff9d5982bdc3f0c727e54896d4e6b0dfa10af3ab4",
}

def key(path):
    m=re.search(r"(Normal|Psych\w*?|Paradoxical|Sleep_State_Misperception)_?(\d+)",path.rsplit("/",1)[-1],re.I)
    if not m:
        raise ValueError("Unmapped export name")
    name=m[1].lower()
    return ("normal" if name=="normal" else "psychophysiological" if name.startswith("psych") else "sleep_state_misperception",int(m[2]))

def inspect():
    response=requests.get(API, headers={"Accept":"application/vnd.mendeley-public-dataset.1+json"},timeout=30)
    response.raise_for_status()
    tables={}
    for entry in response.json():
        name=entry["filename"]
        if name not in FILES:
            continue
        info=entry["content_details"]
        r=requests.get(info["download_url"],timeout=45)
        r.raise_for_status()
        assert len(r.content)==entry["size"] and sha256(r.content).hexdigest()==info["sha256_hash"]==FILES[name]
        rows={}
        with libarchive.memory_reader(r.content) as archive:
            for member in archive:
                if not member.pathname.lower().endswith(".txt"):
                    continue
                rid=key(member.pathname)
                assert rid not in rows
                lines=b"".join(member.get_blocks()).decode("utf-8-sig").splitlines()
                start,=[s.strip()[12:] for s in lines if s.strip().startswith("Start Time: ")]
                parts=start.split()
                dt=datetime.strptime(start,"%m/%d/%Y" if len(parts)==1 else "%m/%d/%Y %I:%M:%S %p")
                rows[rid]=(dt.date(),len(parts)>1)
        assert len(rows)==82
        tables[name]=rows
    t=tables["SpO2_txt.rar"]
    assert all(set(r)==set(t) for r in tables.values()) and set(tables)==set(FILES)
    counts=Counter(x[0] for x in t.values())
    cutoff=datetime(2018,2,14).date()
    dois={}
    for suffix in ("zt4rgyf5yf","zt4rgy5fyf"):
        doi="10.17632/"+suffix+".2"
        rr=requests.get("https://api.datacite.org/dois/"+doi,timeout=30)
        if rr.status_code not in {200,404}:rr.raise_for_status()
        dois[doi]={"registry_http":rr.status_code}
        if rr.ok:
            dois[doi]["title"]=rr.json()["data"]["attributes"]["titles"][0]["title"]
    return dict(source=API,file_sha256=FILES,records=len(t),years_by_export={n:dict(sorted(Counter(x[0].year for x in rows.values()).items())) for n,rows in tables.items()},
        all_three_export_calendar_days_agree=sum(all(rr[k][0]==v[0] for rr in tables.values()) for k,v in t.items()),
        timed_headers_per_export={n:sum(v[1] for v in rows.values()) for n,rows in tables.items()},
        distinct_oximetry_export_calendar_days=len(counts),largest_same_day_group=max(counts.values()),oximetry_headers_after_mgh_object_date=sum(v[0]>cutoff for v in t.values()),
        mgh_public_object_reference_date=cutoff.isoformat(),registry_lookup=dois,
        interpretation="Calendar headers are export metadata. No individual identity or event-waveform synchrony is established by this comparison.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    result=inspect()
    p.parse_args().output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(result)

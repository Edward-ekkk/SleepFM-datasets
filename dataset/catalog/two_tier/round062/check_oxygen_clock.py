"""Test clock shifts between two public exports of the same oximeter channel."""

import argparse
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

import libarchive
import numpy as np
import requests
from scipy.io import loadmat


API="https://data.mendeley.com/public-api/datasets/zt4rgyf5yf/files?version=2&folder_id=root"
EXPECTED={"SpO2.rar":"983f96c27b1a8fa343e9bdbb1da6a01ff064e8fc306d97bbd3ab940d850b1601",
          "SpO2_txt.rar":"dc8327b190d4c630c5e5fb78dc2d5d0979f20275f4347eed1f7c104f729b1810",
          "Flow Events_txt.rar":"ebdab77439222bc225c3ccb8d36eae65e28e00dceb627d67dbea00abee845850",
          "Sleep profile_txt.rar":"75f977aca12f8f9a3337a28ff9d5982bdc3f0c727e54896d4e6b0dfa10af3ab4"}


def record_id(name):
    m=re.search(r"(Normal|Psych\w*?|Paradoxical|Sleep_State_Misperception)_?(\d+)",name,re.I)
    if not m:
        raise ValueError("Unknown group in recording name")
    prefix=m[1].lower()
    group="normal" if prefix=="normal" else "psychophysiological" if prefix.startswith("psych") else "sleep_state_misperception"
    return f"{group}_{int(m[2]):02d}"


def source_files():
    r=requests.get(API,headers={"Accept":"application/vnd.mendeley-public-dataset.1+json"},timeout=30)
    r.raise_for_status()
    selected={a["filename"]:a for a in r.json() if a["filename"] in EXPECTED}
    assert set(selected)==set(EXPECTED)
    signals, logs={},{}
    headers={name:{} for name in EXPECTED if name!="SpO2.rar"}
    for name, row in selected.items():
        info=row["content_details"]
        r=requests.get(info["download_url"],timeout=40)
        r.raise_for_status()
        buf=r.content
        assert len(buf)==row["size"] and sha256(buf).hexdigest()==info["sha256_hash"]==EXPECTED[name]
        with libarchive.memory_reader(buf) as archive:
            for entry in archive:
                path=entry.pathname
                if name=="SpO2.rar" and path.lower().endswith(".mat"):
                    chunks=b"".join(entry.get_blocks())
                    for field, group in loadmat(BytesIO(chunks),simplify_cells=True).items():
                        if field.startswith("__"):
                            continue
                        for native, vector in group.items():
                            key=record_id(native)
                            assert key not in signals
                            signals[key]=np.asarray(vector).ravel()
                if name in headers and path.lower().endswith(".txt"):
                    key=record_id(path.rsplit("/",1)[-1])
                    assert key not in headers[name]
                    content=b"".join(entry.get_blocks()).decode("utf-8-sig")
                    lines=[s.strip() for s in content.splitlines()]
                    start=next(s.removeprefix("Start Time: ") for s in lines if s.startswith("Start Time: "))
                    headers[name][key]=start
                    if name=="SpO2_txt.rar":
                        logs[key]=content
    assert len(signals)==82 and set(signals)==set(logs)
    assert all(set(values)==set(signals) for values in headers.values())
    return signals,logs,headers


def parse_log(text):
    lines=[s.strip() for s in text.splitlines()]
    if "Rate: 30 s" in lines:
        return None
    start=next(s.removeprefix("Start Time: ") for s in lines if s.startswith("Start Time: "))
    dt=datetime.strptime(start,"%m/%d/%Y %I:%M:%S %p") if " " in start else datetime.strptime(start,"%m/%d/%Y")
    base=(dt.hour*3600+dt.minute*60+dt.second)*1_000_000
    points=[]
    for line in lines:
        if not re.match(r"^\d\d:\d\d:\d\d",line):
            continue
        clock,value,*_=line.split(";")
        value=value.strip()
        if not value.isdigit() or not 1<int(value)<=100:
            continue
        h,m,s=clock.strip().replace(",",".").split(":")
        us=(int(h)*3600+int(m)*60+Decimal(s))*1_000_000
        assert us==int(us)
        points.append(((int(us)-base)%(86400*1_000_000),int(value)))
    micros,values=np.asarray(points,dtype=np.int64).T
    ticks=(micros+125000)//250000
    assert np.all(np.diff(ticks)>=0)
    return ticks, (micros+124999)//250000, values,int(np.max(abs(micros-250000*ticks)))


def offsets(raw,ticks,values):
    # Every quarter-second shift for which all anchor observations fit in this MAT.
    choices=np.arange(-ticks.min(),len(raw)-ticks.max(),dtype=np.int64)
    for tick,value in zip(ticks,values):
        choices=choices[raw[choices+tick]==value]
        if not len(choices):
            break
    return choices


def verify_anchors(raw,ticks,values):
    # Pick timestamps from the interior before looking at any MAT value.
    grid=np.linspace(ticks[0],ticks[-1],101)
    inds=np.unique(np.searchsorted(ticks,grid[20:81:5]))
    choices=offsets(raw,ticks[inds],values[inds])
    interior=(ticks>=ticks[inds[0]])&(ticks<=ticks[inds[-1]])
    holdout=interior.copy()
    holdout[inds]=False
    kept=[]
    for shift in choices:
        if np.array_equal(raw[ticks[holdout]+shift],values[holdout]):
            kept.append(int(shift))
    return kept,inds


def validate_full(raw,ticks,values,shifts):
    result=[]
    for lag in shifts:
        idx=ticks+lag
        inside=(idx>=0)&(idx<len(raw))
        matches=raw[idx[inside]]==values[inside]
        outside=int((~inside).sum())
        result.append(dict(shift_seconds=lag/4,compared_numeric_observations=int(inside.sum()),
            differing_numeric_observations=int((~matches).sum()),out_of_range_numeric_observations=outside,
            every_numeric_observation_matches=bool(matches.all() and not outside)))
    return result


def inspect():
    signals,logs,headers=source_files()
    details=[]
    cross=[]
    total_comparisons=0
    for key,log in sorted(logs.items()):
        query=parse_log(log)
        if query is None:
            continue
        ticks,lower_ties,values,error_us=query
        own=signals[key]
        shifts,inds=verify_anchors(own,ticks,values)
        # A known 3-minute displacement leaves every supported lag translated by exactly 720 ticks.
        padded=np.pad(own,(720,0),constant_values=0)
        shifted,_=verify_anchors(padded,ticks,values)
        assert shifted==[lag+720 for lag in shifts]
        validations=validate_full(own,ticks,values,shifts)
        lower_shifts,_=verify_anchors(own,lower_ties,values)
        lower_results=validate_full(own,lower_ties,values,lower_shifts)
        upper_complete=[v["shift_seconds"] for v in validations if v["every_numeric_observation_matches"]]
        lower_complete=[v["shift_seconds"] for v in lower_results if v["every_numeric_observation_matches"]]
        for other, raw in signals.items():
            if other==key:
                continue
            total_comparisons+=1
            matches,_=verify_anchors(raw,ticks,values)
            if matches:
                cross.append(dict(query=key,other=other,matching_offsets=len(matches)))
        times={source:h[key] for source,h in headers.items()}
        delta={}
        for name in ("Flow Events_txt.rar","Sleep profile_txt.rar"):
            reference=times["SpO2_txt.rar"]
            if " " in reference and " " in times[name]:
                transform=lambda s:datetime.strptime(s,"%m/%d/%Y %I:%M:%S %p")
                delta[name]=(transform(times[name])-transform(reference)).total_seconds()
            else:
                delta[name]=None
        details.append(dict(record_id=key,timestamped_numeric_observations=len(ticks),
            distinct_oxygen_values=int(len(np.unique(values))),max_time_rounding_microseconds=error_us,
            anchor_points=len(inds),interior_validation_points=int(((ticks>=ticks[inds[0]])&(ticks<=ticks[inds[-1]])).sum()-len(inds)),
            positions_before_comparing_values=max(0,int(len(own)-(ticks[inds[-1]]-ticks[inds[0]]))),
            surviving_exact_interior_offsets=validations,half_tick_ties=int((lower_ties!=ticks).sum()),
            full_match_shifts_seconds_when_half_ticks_round_down=lower_complete,
            exported_header_clock_difference_from_oxygen_txt_seconds=delta,
            unique_whole_record_shift_under_both_tie_rules=upper_complete[0] if len(upper_complete)==1 and upper_complete==lower_complete else None))
    assert len(details)==21 and total_comparisons==1701
    return dict(source="https://doi.org/10.17632/zt4rgyf5yf.2",source_archive_sha256=EXPECTED,
        original_records=82,regular_30s_exports_skipped=61,irregular_exports_examined=len(details),known_shift_controls_checked=len(details),
        independent_queries_with_unique_interior_offset=sum(len(r["surviving_exact_interior_offsets"])==1 for r in details),
        unique_whole_record_offset=sum(sum(v["every_numeric_observation_matches"] for v in r["surviving_exact_interior_offsets"])==1 for r in details),
        unique_whole_record_offset_under_both_tie_rules=sum(r["unique_whole_record_shift_under_both_tie_rules"] is not None for r in details),
        within_cohort_noncorresponding_record_comparisons=total_comparisons,noncorresponding_record_interior_matches=cross,
        new_supervised_nights=0,records=details)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    result=inspect()
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result["irregular_exports_examined"],result["independent_queries_with_unique_interior_offset"],
          result["unique_whole_record_offset"],len(result["noncorresponding_record_interior_matches"]))

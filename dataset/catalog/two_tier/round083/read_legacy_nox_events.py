"""Compare confirmed manual Nox PG scores to calibrated native signal blocks on the recorded time axis."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sqlite3
import struct
from xml.etree import ElementTree as ET

import numpy as np

from read_legacy_nox import LEADS, download, list_folder

TICKS=10_000_000
DTYPE={"Int16":"<i2","Byte":"u1","Int32":"<i4","UInt32":"<u4","Double":"<f8"}


def net_ticks(t):
    delta=t-datetime(1,1,1)
    return ((delta.days*86400+delta.seconds)*1_000_000+delta.microseconds)*10


def read_blocks(data):
    """Return calibrated arrays with start in 100 ns .NET ticks and native rate. Do not fill gaps."""
    if data[:4]!=b"NOX\x03":raise ValueError("This is not a supported NDF file")
    pos=4;start=rate=None;result=[];fmt=None
    while pos<len(data):
        tag,n=struct.unpack_from("<HI",data,pos);beg=pos+6;pos=beg+n
        if pos>len(data):raise ValueError("Truncated NDF field")
        if tag==256:
            node=ET.fromstring(data[beg:pos].decode("utf-16le").strip("\x00"))
            fmt=node.findtext("Format");unit=node.findtext("Unit")
            scale=float(node.findtext("Scale"));offset=float(node.findtext("Offset"));nominal=float(node.findtext("SamplingRate"))
            if fmt not in DTYPE or not np.isfinite([scale,offset,nominal]).all() or scale==0:
                raise ValueError("Unknown or unusable native calibration")
        elif tag==512:
            t=datetime.strptime(data[beg:pos].decode("utf-16le").strip("\x00"),"%Y%m%dT%H%M%S.%f")
            start=net_ticks(t);rate=None
        elif tag==514:rate=struct.unpack_from("<d",data,beg)[0]
        elif tag==513 and n:
            if start is None or fmt is None:raise ValueError("Missing native time anchor")
            dt=np.dtype(DTYPE[fmt]);fs=nominal if rate is None else rate
            if n%dt.itemsize or not 0<fs<10000:raise ValueError("Invalid block or sampling rate")
            x=np.frombuffer(data,dtype=dt,count=n//dt.itemsize,offset=beg)
            result.append(dict(start=start,hz=fs,values=x.astype("float64")*scale+offset,scale=scale,offset=offset,unit=unit))
    if not result:raise ValueError("Empty native signal")
    return result


def get_manual(data):
    """Use stored scoring keys only; do not mix automatic rows or infer negative labels."""
    con=sqlite3.connect(":memory:")
    try:
        con.deserialize(data);con.execute("pragma query_only=1")
        anchor=dict(con.execute("select key,value from internal_property where key in ('RecordingStart','RecordingStop')"))
        if set(anchor)!={"RecordingStart","RecordingStop"}:raise ValueError("Independent DB time anchors unavailable")
        query=("select m.type,m.starts_at,m.ends_at,m.key_id from scoring_marker m join scoring_key k on k.id=m.key_id "
               "where lower(k.type)='manual' and m.ends_at>m.starts_at and coalesce(m.is_deleted,0)=0")
        rows=[(kind.casefold(),int(a),int(b),key) for kind,a,b,key in con.execute(query) if any(w in kind.casefold() for w in ('apnea','apnoea','hypop'))]
        tables={x[0] for x in con.execute("select name from sqlite_master where type='table'")}
        versions={}
        for t in ("scoring_revision","scoring_revision_to_key","scoring_group","scoring_group_to_key"):
            if t in tables:
                cols=[x[1] for x in con.execute(f"pragma table_info({t})")]
                versions[t]=dict(columns=cols,rows=con.execute(f'select count(*) from {t}').fetchone()[0])
                if 'key_id' in cols:
                    keyset={x[3] for x in rows}
                    if keyset:
                        rows_matched=con.execute(f'select count(*) from {t} where key_id in ('+','.join('?' for _ in keyset)+')',tuple(keyset)).fetchone()[0]
                        versions[t]["links_to_positive_manual_event_keys"]=rows_matched
        return (int(anchor["RecordingStart"]),int(anchor["RecordingStop"])),[(k,a,b) for k,a,b,_ in rows],versions
    finally:con.close()


def event_samples(blocks,a,b):
    """Return calibrated samples for an entire half-open interval contained in one raw block."""
    for block in blocks:
        first=block["start"];rate=block["hz"];x=block["values"]
        if a>=first and (b-first)<=len(x)*TICKS/rate:
            i=ceil((a-first)*rate/TICKS);j=ceil((b-first)*rate/TICKS)
            if i<j<=len(x):return x[i:j]
    return None


def review(row,files):
    raw=download(files["data.ndb"])
    if sha256(raw).hexdigest()!=row["scoring_db"]["sha256"]:raise ValueError("Scoring input differs")
    (begin,end),rows,revisions=get_manual(raw);events=sorted(set(rows))
    chan={};stats={};available=Counter()
    for name in LEADS:
        data=download(files[name]);old=row['native_leads'][name]
        if sha256(data).hexdigest()!=old["sha256"]:raise ValueError(f"Archived {name} input differs")
        blocks=read_blocks(data);chan[name]=blocks
        if sum(len(b['values']) for b in blocks)!=old['payload_samples']:raise ValueError("Independent counts differ")
        latest=max((b['start']-end)/TICKS+len(b['values'])/b['hz'] for b in blocks)
        stats[name]=dict(file_sha256=old["sha256"],samples=old["payload_samples"],unit=blocks[0]["unit"],
                         calibration_scale=blocks[0]["scale"],calibration_offset=blocks[0]["offset"],
                         first_block_offset_from_db_start_s=(min(b['start'] for b in blocks)-begin)/TICKS,
                         last_block_exclusive_end_offset_from_db_stop_s=latest)
    for kind,a,b in events:
        samples={k:event_samples(v,a,b) for k,v in chan.items()}
        for k,v in samples.items():available[k]+=v is not None
        if all(v is not None for v in samples.values()):
            available["all_four"]+=1
            if all(np.isfinite(v).all() for v in samples.values()):available["all_four_finite"]+=1
            if np.all((samples["spo2.ndf"]>0)&(samples["spo2.ndf"]<=100)):available["all_spo2_above_0_and_at_most_100_percent"]+=1
            if all(np.ptp(samples[k])>0 for k in LEADS[:3]):available["all_three_respiratory_series_nonconstant"]+=1
    span=[(b-a)/TICKS for _,a,b in events]
    if not span:raise ValueError("No formally manual respiratory rows in selected group")
    return dict(label=row["label"],scoring_db_sha256=row["scoring_db"]["sha256"],recording_clock_span_h=(end-begin)/TICKS/3600,
                positive_manual_rows=len(rows),unique_manual_intervals=len(events),manual_event_types=dict(Counter(k for k,_,_ in events)),
                all_manual_intervals_inside_db_bounds=all(begin<=a<b<=end for _,a,b in events),
                duration_s_min=min(span),duration_s_max=max(span),revision_metadata=revisions,native_channels=stats,
                event_coverage_counts={k:int(available[k]) for k in (*LEADS,"all_four","all_four_finite",
                    "all_spo2_above_0_and_at_most_100_percent","all_three_respiratory_series_nonconstant")})


def selected(data):
    seen=set();chosen=[]
    for r in data["records"]:
        s=r.get("scoring_db",{}).get("tables",{}).get("scoring_marker",{})
        if not s.get("distinct_positive_manual_type_start_end"):continue
        key=tuple(r["native_leads"][k]["sha256"] for k in LEADS)+(s["manual_interval_multiset_sha256"],)
        if key not in seen:chosen.append(r);seen.add(key)
    return chosen


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("public_receipt",type=Path);ap.add_argument("output",type=Path)
    args=ap.parse_args();records=selected(json.loads(args.public_receipt.read_bytes()))
    out=[review(r,list_folder(r["provider_url"])[2]) for r in records]
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding='utf8')

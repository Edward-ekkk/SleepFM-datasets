"""Link native Indian oxygen marks to clinical events and replay the frozen window decisions."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_FLOOR
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
import zipfile

import numpy as np

HERE=Path(__file__).resolve().parent
EXT=HERE.parent/"isleeps_extension"
sys.path.insert(0,str(EXT))
from prepare_extension import arrsha, check, iterjsonl, jsonread, save, sha
from event_type_breakdown import APNEA,HYPOPNEA


def oxygen_table(path):
    with zipfile.ZipFile(path) as z:
        wb=ET.fromstring(z.read("xl/workbook.xml"))
        sheet=next((s for s in wb.findall(".//{*}sheet") if s.get("name")=="SpO2 Events"),None)
        if sheet is None:
            return {}
        rid=next(v for k,v in sheet.attrib.items() if k.endswith("}id"))
        dest=next(r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")) if r.get("Id")==rid)
        dest=dest.lstrip("/") if dest.startswith("/") else "xl/"+dest
        strings=["".join(t.text or "" for t in s.findall(".//{*}t")) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in z.namelist() else []
        rows={}
        for row in ET.fromstring(z.read(dest)).findall(".//{*}row"):
            cells={}
            for c in row.findall("{*}c"):
                k=c.get("r").rstrip("0123456789")
                v=c.findtext("{*}v","")
                if c.get("t")=="s" and v:v=strings[int(v)]
                if c.get("t")=="inlineStr":v="".join(t.text or "" for t in c.findall(".//{*}t"))
                cells[k]=v
            rows[int(row.get("r"))]=cells
        return rows


def marks(table, base, n):
    if not table:return "missing_table",[],{}
    entries=[r for i,r in table.items() if i>=9 and any(r.get(k) for k in "ABCD")]
    names=Counter(r.get("D","") for r in entries)
    if table[3].get("B")!="%":return "unverified_unit",[],dict(names)
    if not entries:return "empty_table",[],dict(names)
    check(table[8].get("A")=="Time start" and table[8].get("B")=="Time end","oxygen event header")
    try:
        anchor=Decimal(table[2]["B"])*86400-base
    except (KeyError,InvalidOperation):
        return "unverified_clock",[],dict(names)
    if abs(anchor)>600:return "unverified_clock",[],dict(names)
    out=[]
    for r in entries:
        if r.get("D","").strip().lower()!="desaturation":continue
        try:
            a,b=(Decimal(r[k])*86400-base for k in "AB")
        except (KeyError,InvalidOperation):
            return "unverified_clock",[],dict(names)
        if b<=a or a<0 or a>=n or b>n+1:return "unverified_clock",[],dict(names)
        try:
            v=Decimal(r["C"])
            if not v.is_finite() or not 0<=v<=100:v=None
        except (KeyError,InvalidOperation):
            v=None
        out.append((a,v))
    return ("populated" if out else "no_desaturation_rows"),out,dict(names)


def event_classes(resp, status, oxygen, lag):
    hits=[[] for _ in resp]
    owners=[[] for _ in oxygen]
    # Keep exact decimal onset precision when an interval edge falls on a marking boundary.
    times=sorted((m[0],j) for j,m in enumerate(oxygen))
    from bisect import bisect_left,bisect_right
    sorted_starts=[x[0] for x in times]
    for i,e in enumerate(resp):
        a,b=Decimal(e["source_onset_decimal_seconds"]),Decimal(e["source_end_decimal_seconds"])
        left=bisect_left(sorted_starts,a)
        right=bisect_right(sorted_starts,b+lag)
        hits[i]=[j for _,j in times[left:right]]
        for j in hits[i]:owners[j].append(i)
    hyp=[]
    for i,e in enumerate(resp):
        if e["event_name"].lower() not in HYPOPNEA:continue
        if status!="populated":label=status
        elif not hits[i]:label="no_temporal_match"
        elif len(hits[i])!=1 or len(owners[hits[i][0]])!=1:label="ambiguous"
        else:
            value=oxygen[hits[i][0]][1]
            label="invalid_mark_value" if value is None else "ge4" if value>=4 else "3_to_lt4" if value>=3 else "lt3"
        hyp.append((e["start_sample32"],e["end_sample32"],label))
    return hyp


def count_windows(hyp,left,scored,p,t):
    # A center qualifies when both intervals overlap by at least 160 samples.
    labels=[set() for _ in left]
    for a,b,group in hyp:
        if b-a<160:continue
        lo=np.searchsorted(left,a-160,side="left")
        hi=np.searchsorted(left,b-160,side="right")
        for j in range(lo,hi):labels[j].add(group)
    counts={}
    for i,grp in enumerate(labels):
        k=next(iter(grp)) if len(grp)==1 else "mixed" if grp else "union_only"
        row=counts.setdefault(k,dict(known=0,scored=0,both_tp=0,pressure_only_tp=0,thermal_only_tp=0,both_fn=0))
        row["known"]+=1
        if scored[i]:
            row["scored"]+=1
            key=("both_fn","thermal_only_tp","pressure_only_tp","both_tp")[int(p[i])*2+int(t[i])]
            row[key]+=1
    return counts


def verify_matches(resp,table_status,marks,hyp,lag,left,scored,p,t,counts):
    """Independent all-pairs graph on exact times and direct sample overlap on each center."""
    def ticks(x):
        v=Decimal(x)*10**12
        check(v==int(v),"event time is finer than a picosecond")
        return int(v)
    starts=np.asarray([ticks(e["source_onset_decimal_seconds"]) for e in resp],dtype=np.int64)
    ends=np.asarray([ticks(e["source_end_decimal_seconds"]) for e in resp],dtype=np.int64)
    times=np.asarray([ticks(v) for v,_ in marks],dtype=np.int64)
    adjacent=(starts[:,None]<=times)&(ends[:,None]+lag*10**12>=times)
    by_event,by_mark=adjacent.sum(axis=1),adjacent.sum(axis=0)
    groups=[]
    for ix,event in enumerate(resp):
        if event["event_name"].lower() not in HYPOPNEA:continue
        group=table_status
        if table_status=="populated":
            group="no_temporal_match"
            if by_event[ix]:
                j=np.flatnonzero(adjacent[ix])[0]
                group="ambiguous"
                if by_event[ix]==by_mark[j]==1:
                    val=marks[j][1]
                    group="invalid_mark_value" if val is None else ("lt3","3_to_lt4","ge4")[int(val>=3)+int(val>=4)]
        groups.append(group)
    check(groups==[h[2] for h in hyp],"independent event link audit")
    labels=np.array(groups,dtype=object)
    aa=np.array([a for a,b,k in hyp],dtype=np.int64)
    bb=np.array([b for a,b,k in hyp],dtype=np.int64)
    central=[]
    for l in left:
        eligible=labels[np.minimum(l+320,bb)-np.maximum(l,aa)>=160]
        central.append("union_only" if not len(eligible) else eligible[0] if np.all(eligible==eligible[0]) else "mixed")
    check(set(central)==set(counts),"independent group inventory")
    for g in set(central):
        use=np.array(central)==g
        c=counts[g]
        k=use&scored
        check(c["known"]==int(use.sum()) and c["scored"]==int(k.sum())
              and [c[x] for x in ("both_fn","thermal_only_tp","pressure_only_tp","both_tp")]
              ==np.bincount((p[k].astype(int)*2+t[k]),minlength=4).tolist(),"independent center and detection audit")


def main(args):
    ds=args.dataset.resolve()
    sys.path[:0]=[str(ds/"scripts"),str(ds)]
    import qc_isleeps as qc
    from experiment_ready import prepare, common
    full=jsonread(HERE.parent/"india_roster/results.json")
    frozen=jsonread(EXT/"results.json")
    roster=jsonread(EXT/"fixed95.json")
    family=jsonread(EXT/"event_type_results.json")
    ep=ds/"experiment_ready/evidence/source_events.jsonl"
    rp=ds/"experiment_ready/registry.jsonl"
    check(sha(ep)==roster["audited_native_events_sha256"] and sha(rp)==roster["native_registry_sha256"],"source event and plan registrations")
    rg={r["record_id"]:r for r in iterjsonl(rp) if r["dataset_id"]=="isleeps_combined"}
    previous={r["record_id"]:r for r in frozen["records"]}
    families={r["record_id"]:r for r in family["records"]}
    events=defaultdict(list)
    for r in iterjsonl(ep):
        if r["dataset_id"]=="isleeps_combined":events[r["record_id"]].append(r)
    records=[]
    for night in full["records"]:
        rid=night["record_id"]
        out=dict(record_id=rid,status=night["status"])
        records.append(out)
        if rid!=night["canonical_id"]:
            out["canonical_id"]=night["canonical_id"]
            continue
        book=args.raw/(rid+".xlsx")
        check(sha(book)==night["original_workbook_sha256"],"original workbook "+rid)
        n=night["duration_seconds"]
        layout=qc.edf_layout(args.raw/(rid+".edf"))
        check(layout["duration"]==n,"EDF clock span")
        native=qc.parse_labels(book,layout)
        check(native["sleep_profile_to_edf_start_offset_seconds"]==night["clock_stage_offset_seconds"],"verified stage clock")
        clinical,_=qc.raster_labels(native,n)
        main_sheet=qc.workbook_sheets(book)["Sleep profile"]["rows"]
        anchor=Decimal(main_sheet[2]["B"])
        base=anchor.to_integral_value(rounding=ROUND_FLOOR)*86400+layout["clock_seconds"]
        if anchor*86400-base>43200:base+=86400
        if anchor*86400-base< -43200:base-=86400
        table=oxygen_table(book)
        status,oxygen,types=marks(table,base,n)
        marked=events[rid]
        check(all(e["source_label_sha256"]==night["original_workbook_sha256"] for e in marked),"event provenance")
        resp=[e for e in marked if e["event_name"].lower() in APNEA|HYPOPNEA|{"rera"}]
        starts=np.arange(900,n-980+1,10,dtype=np.int64)
        raster,unc,_,_=prepare.source_rasters(dict(dataset_id="isleeps_combined",record_id=rid),marked,n*32)
        y=common.make_targets(starts,raster,clinical["event"]>=0,clinical["sleep"],precise_unknown_samples=unc)["respiratory_target"]
        check(arrsha(y,"i1")==night["target_grid_sha256"],"full known labels "+rid)
        apnea=np.zeros(n*32,np.uint8);hyp=np.zeros_like(apnea)
        for e in resp:
            a,b=max(0,e["start_sample32"]),min(n*32,e["end_sample32"])
            if e["event_name"].lower() in HYPOPNEA:hyp[a:b]=1
            elif e["event_name"].lower() in APNEA:apnea[a:b]=1
        mask=(y==1)&(common.exact_binary_targets(hyp,starts)==1)&(common.exact_binary_targets(apnea,starts)==0)
        scored=np.zeros(len(y),bool);p=np.zeros_like(scored);t=np.zeros_like(scored)
        if night["status"]=="scored":
            rec=previous[rid]
            plan=ds/rg[rid]["plan_path"]
            check(sha(plan)==rec["source_plan_sha256"],"registered start clock")
            with np.load(plan,allow_pickle=False) as z:
                shared=z["input_starts_seconds"][z["respiratory_target"]>=0]
            idx=np.searchsorted(starts,shared)
            check(np.array_equal(starts[idx],shared),"source clock")
            with np.load(args.predictions/(rid+".npz"),allow_pickle=False) as z:
                check(np.array_equal(y[idx],z["targets"]),"shared class labels")
                scored[idx]=True
                for key,arr in (("pressure",p),("thermal",t)):
                    score=z[key]
                    check(arrsha(score,"<f4")==rec["probability_sha256"][key],"verified frozen probabilities")
                    arr[idx]=score>=frozen["threshold"]
            f=families[rid]["groups"]["hypopnea_only"]
            check([int((s&mask).sum()) for s in (scored,p,t)]==[f[k] for k in ("common_known_positive","pressure_tp","thermal_tp")],"prior family counts")
        out.update(oxygen_status=status,worksheet_event_names=types,accepted_timed_marks=len(oxygen),native_hypopneas=int(sum(e["event_name"].lower() in HYPOPNEA for e in resp)),lags={})
        for lag in (0,10,20):
            hs=event_classes(resp,status,oxygen,lag)
            c=count_windows(hs,(starts[mask]+40)*32,scored[mask],p[mask],t[mask])
            verify_matches(resp,status,oxygen,hs,lag,(starts[mask]+40)*32,scored[mask],p[mask],t[mask],c)
            check(sum(v["known"] for v in c.values())==mask.sum(),"known hypopnea partition")
            out["lags"][str(lag)]=dict(events=dict(Counter(x[2] for x in hs)),windows=c)
    check(len(records)==95 and sum(r["status"]=="scored" for r in records)==83,"fixed denominator")
    save(args.output,dict(protocol_sha256=sha(HERE/"protocol.json"),independent_graph_and_overlap_checks=True,full_roster_result_sha256=sha(HERE.parent/"india_roster/results.json"),
         frozen_result_sha256=sha(EXT/"results.json"),cutoff=frozen["threshold"],records=records))


if __name__=="__main__":
    q=argparse.ArgumentParser(description=__doc__)
    for key in ("dataset","raw","predictions","output"):q.add_argument("--"+key,type=Path,required=True)
    main(q.parse_args())

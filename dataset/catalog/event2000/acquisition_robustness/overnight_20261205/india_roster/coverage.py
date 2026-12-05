"""Trace every fixed iSLEEPS release ID from the original workbook to the coverage denominator."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import hashlib
import json
from pathlib import Path
import sys
import zipfile
from xml.etree import ElementTree as ET

import numpy as np
import pyedflib

HERE=Path(__file__).resolve().parent
EXT=HERE.parent/"isleeps_extension"
sys.path.insert(0,str(EXT))
from prepare_extension import check, jsonread, save, sha, iterjsonl


def digest(array):
    return hashlib.sha256(array.tobytes()).hexdigest()


def grid(t):
    s=t*32
    nearest=s.to_integral_value()
    return int(nearest if abs(s-nearest)<=Decimal("0.000002")*32 else s.to_integral_value(rounding=ROUND_CEILING))


def merged(pairs):
    out=[]
    for a,b in sorted(pairs):
        if a>=b:
            continue
        if out and a<=out[-1][1]:
            out[-1]=(out[-1][0],max(b,out[-1][1]))
        else:
            out.append((a,b))
    return out


def interval_targets(starts,sleep,body_seconds,unknown,positive):
    # All lengths are integer samples. Only the ten-second center must be known.
    left=(starts+40)*32
    right=left+320
    valid=np.zeros(len(starts),bool)
    for a,b in merged(sleep):
        valid|=(left>=a)&(right<=b)
    for a,b in merged(body_seconds+unknown):
        valid&=~((right>a)&(left<b))
    target=np.zeros(len(starts),np.int8)
    for a,b in merged(positive):
        target[np.minimum(right,b)-np.maximum(left,a)>=160]=1
    target[~valid]=-1
    return target


def raw_oxygen_sheet(path):
    with zipfile.ZipFile(path) as z:
        book=ET.fromstring(z.read("xl/workbook.xml"))
        sheet=next(s for s in book.findall(".//{*}sheet") if s.get("name")=="SpO2")
        rid=next(v for k,v in sheet.attrib.items() if k.endswith("}id"))
        ref=next(r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")) if r.get("Id")==rid)
        part=ref.lstrip("/") if ref.startswith("/") else "xl/"+ref
        table=ET.fromstring(z.read(part))
        ss=["".join(t.text or "" for t in s.findall(".//{*}t")) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in z.namelist() else []
        def value(cell):
            v=cell.findtext("{*}v")
            if cell.get("t")=="s":
                return ss[int(v)]
            if cell.get("t")=="inlineStr":
                return "".join(t.text or "" for t in cell.findall(".//{*}t"))
            return v
        pairs={c.get("r"):value(c) for c in table.findall(".//{*}c")}
        values=[]
        missing=0
        for k,stamp in pairs.items():
            if not k.startswith("A") or int(k[1:])<9 or stamp in (None,""):
                continue
            try:
                values.append(float(pairs.get("B"+k[1:],"")))
            except (ValueError,TypeError):
                missing+=1
        return dict(workbook_unit=pairs.get("B3"),reported_period_seconds=float(pairs["B6"]),reported_values=len(values),
                    nonnumeric_values=missing,min_value=min(values) if values else None,max_value=max(values) if values else None)


def inspect_record(rid,raw,entry,meta,events,qc,prepare,common):
    edf,book=(raw/(rid+ext) for ext in (".edf",".xlsx"))
    check(sha(edf)==entry["publisher_EDF_SHA256"]==meta["source_edf_sha256"],rid+" EDF")
    check(sha(book)==entry["publisher_XLSX_SHA256"],rid+" workbook")
    check(entry["publisher_XLSX_SHA256"]==meta["source_xlsx_sha256"],rid+" catalog XLSX")
    layout=qc.edf_layout(edf)
    n=int(layout["duration"])
    check(n==layout["duration"]==meta["duration_seconds"],rid+" duration")
    labels=qc.parse_labels(book,layout)
    source,agreement=qc.raster_labels(labels,n)
    check(not labels["unknown_stage_values"] and labels["flow_sheet_path"] and agreement==meta["annotation_consistency"]
          and not agreement["stage_overlap_conflict_seconds"] and not labels["event_nonpositive_durations"],rid+" stage/flow evidence")
    check(abs(labels["sleep_profile_to_edf_start_offset_seconds"])<=600 and labels["stage_grid_max_error_seconds"]<.002
          and abs(labels["sleep_profile_to_edf_start_offset_seconds"]+labels["flow_anchor_minus_sleep_anchor_seconds"])<=600
          and labels["stage_first_onset_seconds"]>=-30.01 and labels["stage_end_beyond_signal_seconds"]<=60,rid+" clock")
    disagree=agreement["event_sheet_sleep_stage_disagreement"]
    judgments=disagree+agreement["event_sheet_sleep_stage_agreement"]
    check(judgments<20 or disagree/judgments<=.05,rid+" source stage concordance")
    sheets=qc.workbook_sheets(book)
    stage_rows,flow_rows=(sheets[k]["rows"] for k in ("Sleep profile","Flow Events"))
    anchor=Decimal(stage_rows[2]["B"])
    base=anchor.to_integral_value(rounding=ROUND_FLOOR)*86400+layout["clock_seconds"]
    if anchor*86400-base>43200:base+=86400
    if anchor*86400-base< -43200:base-=86400
    def sec(x):
        return Decimal(x)*86400-base
    flow={k:v for k,v in flow_rows.items() if k>=9 and v.get("A") and v.get("D")}
    check(set(flow)=={e["source_row"] for e in events} and len(flow)==len(events),rid+" original flow rows")
    positive,unknown,body,sleep=[],[],[],[]
    signatures=[]
    for i,r in stage_rows.items():
        if i>=9 and r.get("A") and r.get("B"):
            check(r["B"] in qc.STAGE,rid+" stage name")
            if qc.STAGE[r["B"]]>0:
                # Model's whole-second stage mask with the registered 2ms near-integer cleanup.
                start=qc.clean_seconds(float(sec(r["A"])))
                a=int(np.ceil(start-1e-6)); b=int(np.floor(start+30+1e-6))
                sleep.append((32*max(0,a),32*min(n,b)))
    for e in events:
        row=flow[e["source_row"]]
        start,end=sec(row["A"]),sec(row["B"])
        name=row["D"].strip()
        a,b=grid(start),grid(end)
        check(name==e["event_name"] and Decimal(e["source_onset_decimal_seconds"])==start
              and Decimal(e["source_end_decimal_seconds"])==end and (a,b)==(e["start_sample32"],e["end_sample32"])
              and e["source_label_sha256"]==entry["publisher_XLSX_SHA256"],rid+" exact event intervals")
        is_pos=name.lower() in prepare.ISLEEPS_POSITIVE_NAMES
        check(e["apnea_hypopnea_positive"]==is_pos and e["source_interval_status"]=="ready",rid+" native event map")
        signatures.append((a,b,name))
        if is_pos:positive.append((a,b))
        if e["uncertain_interval_mask"]:unknown.append((a,b))
        if name=="Body event":
            body.append((int(np.floor(qc.clean_seconds(float(start))))*32,int(np.ceil(qc.clean_seconds(float(end))))*32))
    starts=np.arange(900,n-900-80+1,10,dtype=np.int64)
    y=interval_targets(starts,sleep,body,unknown,positive)
    raster,unc,_,_=prepare.source_rasters({"dataset_id":"isleeps_combined","record_id":rid},events,n*32)
    prior=common.make_targets(starts,raster,source["event"]>=0,source["sleep"],precise_unknown_samples=unc)["respiratory_target"]
    check(np.array_equal(y,prior),rid+" independently rebuilt window targets")
    info=dict(record_id=rid,canonical_id=entry["canonical_id"],duration_seconds=n,geometric=len(y),known=int((y>=0).sum()),
              unknown=int((y<0).sum()),positive=int((y==1).sum()),native_flow_annotations=len(events),native_positive_annotations=len(positive),
              clock_stage_offset_seconds=labels["sleep_profile_to_edf_start_offset_seconds"],clock_flow_minus_stage_seconds=labels["flow_anchor_minus_sleep_anchor_seconds"],
              original_edf_sha256=entry["publisher_EDF_SHA256"],original_workbook_sha256=entry["publisher_XLSX_SHA256"],
              target_grid_sha256=digest(y),event_intervals_sha256=hashlib.sha256(json.dumps(sorted(signatures)).encode()).hexdigest(),
              event_rows_with_attached_stage=sum(bool(row.get("E","").strip()) for row in flow.values()),
              source_stage_epochs=len(labels["stage_rows"]),stage_grid_sha256=digest(source["stage5"]))
    if rid in ("SN1","SN2"):
        oxy=next(c for c in meta["full_signal_qc"]["channels"] if c["name"]=="SPO2")
        info["oximetry_source"]={**raw_oxygen_sheet(book),"edf_unit":oxy["unit"],"edf_frequency_hz":oxy["sampling_hz"],
                                "edf_physical_min_observed":oxy["minimum"],"edf_physical_max_observed":oxy["maximum"]}
    return info


def main(args):
    dataset=args.dataset.resolve()
    sys.path[:0]=[str(dataset/"scripts"),str(dataset)]
    import qc_isleeps as qc
    from experiment_ready import prepare,common
    fixed=jsonread(EXT/"fixed95.json")
    meta_file=dataset/"catalog/records_isleeps_combined.jsonl"
    event_file=dataset/"experiment_ready/evidence/source_events.jsonl"
    check(sha(meta_file)==fixed["catalog_sha256"] and sha(event_file)==fixed["audited_native_events_sha256"],"pinned source catalogs")
    meta={x["record_id"]:x for x in iterjsonl(meta_file)}
    events=defaultdict(list)
    for e in iterjsonl(event_file):
        if e["dataset_id"]=="isleeps_combined":
            events[e["record_id"]].append(e)
    historical=jsonread(EXT/"deployment_coverage.json")
    check(sha(EXT/"source/native_summary.json")==historical["source_sha256"] and sha(EXT/"results.json")==historical["results_sha256"],"previous coverage binding")
    old={r["record_id"]:r for r in historical["records"]}
    src={r["record_id"]:r for r in jsonread(EXT/"source/native_summary.json")["records"]}
    results=[]
    for entry in fixed["records"]:
        rid=entry["record_id"]
        r=inspect_record(rid,args.raw,entry,meta[rid],events[rid],qc,prepare,common)
        if rid in old:
            o=old[rid]
            check(r["known"]==o["all_known"] and r["positive"]==o["all_positive"],rid+" published full clock")
            r.update(status="scored",emitted_known=o["emitted_known"],emitted_positive=o["emitted_positive"],detected=o["detected"])
        else:
            check(src[rid]["status"]=="held",rid+" hold")
            if rid!=entry["canonical_id"]:status="duplicate_release"
            elif entry["original_adapter_issues"] and any("missing_required_channels:Abdo"==v for v in entry["original_adapter_issues"]):status="missing_abdominal_belt"
            elif rid in ("SN42","SN57"):status="prior_transient_or_rail_quality_hold"
            elif rid=="SN2":status="unresolved_continuous_oximetry_calibration"
            elif rid=="SN1":status="all_four_required_leads_constant"
            else:raise ValueError(rid+" unclassified hold")
            r.update(status=status,emitted_known=0,emitted_positive=0,detected=dict(pressure=0,thermal=0))
        results.append(r)
    by_id={r["record_id"]:r for r in results}
    check(len(results)==len(by_id)==95 and set(old).issubset(by_id) and not set(by_id).intersection(fixed["pilot_ids"]),"95 nonpilot roster")
    alias,canonical=(by_id[k] for k in ("SN28","SN15"))
    check(alias["canonical_id"]==canonical["record_id"] and alias["target_grid_sha256"]==canonical["target_grid_sha256"]
          and alias["event_intervals_sha256"]==canonical["event_intervals_sha256"]
          and alias["stage_grid_sha256"]==canonical["stage_grid_sha256"],"alias clock and model labels")
    with pyedflib.EdfReader(str(args.raw/"SN15.edf")) as x, pyedflib.EdfReader(str(args.raw/"SN28.edf")) as y:
        check(x.getSignalLabels()==y.getSignalLabels(),"alias channel inventory")
        for i in range(x.signals_in_file):
            check(x.getSampleFrequency(i)==y.getSampleFrequency(i) and np.array_equal(x.readSignal(i,digital=True),y.readSignal(i,digital=True)),
                  "alias digital signal "+str(i))
        alias_channels=x.signals_in_file
    unique=[r for r in results if r["record_id"]==r["canonical_id"]]
    check(len(unique)==94 and len(old)==83 and alias_channels==28,"fixed population and alias proof")
    def summary(rows):
        d={k:sum(r[k] for r in rows) for k in ("geometric","known","unknown","positive","emitted_known","emitted_positive")}
        check(d["known"]+d["unknown"]==d["geometric"] and d["emitted_positive"]<=d["positive"],"count reconciliation")
        d.update(nights=len(rows),known_coverage=d["emitted_known"]/d["known"] if d["known"] else None)
        for k in ("pressure","thermal"):
            tp=sum(r["detected"][k] for r in rows)
            d[k]=dict(tp=tp,detected_over_all_known_positive=tp/d["positive"] if d["positive"] else None,
                      recall_on_emitted_positive=tp/d["emitted_positive"] if d["emitted_positive"] else None)
        return d
    groups={status:summary([r for r in unique if r["status"]==status]) for status in sorted({r["status"] for r in unique})}
    out=dict(protocol_sha256=sha(HERE/"protocol.json"),fixed_roster_sha256=sha(EXT/"fixed95.json"),
             deployment_coverage_sha256=sha(EXT/"deployment_coverage.json"),duplicate_equal_digital_channels=alias_channels,
             by_status=groups,all_canonical=summary(unique),unique_held=summary([r for r in unique if r["status"]!="scored"]),
             without_all_constant=summary([r for r in unique if r["record_id"]!="SN1"]),records=results)
    save(args.output,out)
    print({k:out[k] for k in ("all_canonical","unique_held","without_all_constant")})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("dataset","raw","output"):
        p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())

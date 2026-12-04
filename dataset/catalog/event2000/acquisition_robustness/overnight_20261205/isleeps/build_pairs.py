"""Rebuild the five fixed iSLEEPS paired airflow views from the publisher's EDF/XLSX."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def array_sha(values, dtype):
    return hashlib.sha256(np.asarray(values, dtype=dtype).tobytes()).hexdigest()


def ensure(condition, msg):
    if not condition:
        raise ValueError(msg)


def load(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_bytes((json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf8"))


def selected(path, ids):
    with path.open(encoding="utf8") as stream:
        return [r for r in map(json.loads, stream) if r.get("dataset_id")=="isleeps_combined" and r["record_id"] in ids]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ["dataset","raw","protocol","roster","gate","prior","out"]:
        parser.add_argument("--"+arg, type=Path, required=True)
    args=parser.parse_args()
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    ds=args.dataset.resolve()
    sys.path[:0]=[str(ds/"scripts"),str(ds)]
    import qc_isleeps as qc
    from experiment_ready.common import exact_binary_targets, make_targets, strict_starts
    from experiment_ready.prepare import source_rasters

    protocol=load(args.protocol)
    ids=protocol["record_ids"]
    rows={r["record_id"]:r for r in load(args.roster)["records"] if r["dataset_id"]=="isleeps_combined"}
    ensure(set(rows)==set(ids), "fixed five roster")
    gate=load(args.gate)
    prior=load(args.prior)
    ensure(gate["status"]=="COMPLETE" and gate["error_references"]==0 and prior["manifest_sha256"]==sha(args.roster)
           and prior["dedup_receipt_sha256"]==sha(args.gate), "prior fitted gate linkage")
    shhs={r["record_key"]:r for r in gate["records"]}
    evidence=ds/"experiment_ready/evidence"
    mesa_file=evidence/"mesa_mros_duplicate_screen.json"
    mesa=load(mesa_file)
    mesa_rows={r["record_id"]:r for r in mesa["per_new_record"] if r["dataset_id"]=="isleeps_combined"}
    catalog=ds/"catalog/records_isleeps_combined.jsonl"
    originals={r["record_id"]:r for r in selected(catalog,ids)}
    event_file=evidence/"source_events.jsonl"
    events=selected(event_file,ids)
    for rid in ids:
        r=rows[rid]; s=originals[rid]; edf=args.raw/(rid+".edf"); book=args.raw/(rid+".xlsx")
        ensure(sha(edf)==s["source_edf_sha256"] and sha(book)==s["source_xlsx_sha256"], "original files "+rid)
        m=mesa_rows[rid]; g=shhs[r["record_key"]]
        ensure(m["admission"]=="PASS" and m["source_sha256"]==s["source_edf_sha256"] and
               m["existing_registered_records_signal_checked"]==5542 and not m["unresolved_candidate"] and
               g["release_for_frozen_inference"] and g["fitted_nights_screened"]==6173 and
               g["related_unfitted_visits_checked"]==122 and g["source_signal_sha256"]==r["source_signal_sha256"], "record gate "+rid)
        oldfile=ds/r["signal_path"]
        planfile=ds/r["source_plan_path"]
        ensure(sha(oldfile)==r["source_signal_sha256"] and sha(planfile)==r["source_plan_sha256"]
               and r["reference_intervals_sha256"]==sha(event_file), "thermal reference "+rid)
        with np.load(oldfile,allow_pickle=False) as z:
            old,old_valid,old_event,old_sleep=z["x"],z["signal_valid_1s"],z["event"],z["sleep"]
        layout=qc.edf_layout(edf)
        n=r["record_duration_seconds"]
        ensure(layout["duration"]==n and old.shape==(4,n*32), "continuous same EDF clock "+rid)
        labels=qc.parse_labels(book,layout)
        raw_labels,_=qc.raster_labels(labels,n)
        score_rows={v["source_row"]:v for v in labels["event_rows"]}
        ev=[v for v in events if v["record_id"]==rid]
        ensure(set(score_rows)=={v["source_row"] for v in ev} and all(
            score_rows[v["source_row"]]["event_name"]==v["event_name"] and v["source_label_sha256"]==s["source_xlsx_sha256"] for v in ev),
            "input XLSX event row identity")
        mapping=qc.selected_channel_map(layout)
        channels=layout["channels"]
        ensure(all(channels[i]["name"]==s["four_channel_mapping"][k] for k,i in mapping.items()), "source mapping")
        header=[c for c in channels if c["name"]=="Pressure Flow"]
        ensure(len(header)==1 and header[0]["fs"]==256 and channels[mapping["Flow"]]["fs"]==32, "independent pressure/thermal channels")
        qc_data=s["full_signal_qc"]
        selected_qc={c["name"]:c for c in qc_data["channels"]}
        ensure(all(not selected_qc[name]["all_constant"] for name in ["Pressure Flow",*s["four_channel_mapping"].values()]), "whole night constant channel")
        thermal,trace=qc.extract32(edf,layout,mapping,n,qc_data)
        pressure,pressure_trace=qc.extract32(edf,layout,{"Flow":header[0]["index"]},n,qc_data)
        tvalid,_=qc.signal_mask(thermal)
        ensure(np.array_equal(tvalid,old_valid), "thermal source QC replay")
        precalc=thermal.copy()
        precalc[0]=pressure[0]
        pvalid,_=qc.signal_mask(precalc)
        tn,_=qc.normalize(thermal,tvalid)
        pn,_=qc.normalize(precalc,pvalid)
        ensure(np.array_equal(tn,old), "original normalized thermal arrays")
        ensure(np.array_equal(raw_labels["event"][tvalid],old_event[tvalid]) and np.array_equal(raw_labels["sleep"][tvalid],old_sleep[tvalid]),
               "source workbook known mask versus registered npz")
        # Both preparations use identical physical companions. Keep thermal-normalized companions fixed
        # on common centers, even if any view-specific invalid intervals changed whole-night statistics.
        geom=np.arange(900,n-900-80+1,10,dtype=np.int64)
        ts,_=strict_starts(tvalid,tn)
        ps,_=strict_starts(pvalid,pn)
        tm=np.isin(geom,ts)
        pm=np.isin(geom,ps)
        positive,unc,_,_=source_rasters(r,ev,n*32)
        target=make_targets(geom,positive,raw_labels["event"]>=0,raw_labels["sleep"],precise_unknown_samples=unc)["respiratory_target"]
        marked=exact_binary_targets(positive,geom)
        with np.load(planfile,allow_pickle=False) as plan:
            ensure(np.array_equal(geom[tm],plan["input_starts_seconds"])
                   and np.array_equal(target[tm],plan["respiratory_target"]), "thermal source grid and exact known/unknown targets")
        ensure(np.array_equal(target[target>=0],marked[target>=0]), "author source-positive target grid")
        ensure(np.array_equal(pn[1:,np.repeat(pvalid&tvalid,32)],tn[1:,np.repeat(pvalid&tvalid,32)]),
               "companion normalization changed across common windows; do not score")
        fp=out/(rid+".npz")
        np.savez_compressed(fp,x_thermal=tn,pressure_flow=pn[0],starts=geom,targets=target,source_marked=marked,
                            pressure_valid=pm,thermal_valid=tm,pressure_valid_1s=pvalid,thermal_valid_1s=tvalid)
        def counts(mask):
            return dict(valid=int(mask.sum()),known=int((mask&(target>=0)).sum()),positive=int((mask&(target==1)).sum()),
                        negative=int((mask&(target==0)).sum()),unknown=int((mask&(target<0)).sum()),source_marked_positive=int((mask&(marked==1)).sum()))
        receipt=dict(record_id=rid,status="complete",duration_s=n,gate_record_key=r["record_key"],signal_sha256=sha(oldfile),
            source_plan_sha256=sha(planfile),edf_sha256=s["source_edf_sha256"],xlsx_sha256=s["source_xlsx_sha256"],urls=s["source_urls"],
            source_clock_offset_s=labels["sleep_profile_to_edf_start_offset_seconds"],source_flow_sheet_offset_s=labels["flow_anchor_minus_sleep_anchor_seconds"],
            native_event_counts={k:sum(v["event_name"]==k for v in ev) for k in sorted({v["event_name"] for v in ev})},
            native_positive_events=sum(v["apnea_hypopnea_positive"] for v in ev),
            selected_channels=trace,pressure_channel=pressure_trace[0],single_record_input=True,
            pressure_digital_waveform_sha256=selected_qc["Pressure Flow"]["digital_samples_sha256"],
            thermal_digital_waveform_sha256=selected_qc["Flow Th"]["digital_samples_sha256"],
            original_normalized_thermal_and_companions_exact=True,common_normalized_companions_exact=True,
            old_source_plan_exact=True,full_source_gate={"SHHS_fitted":6173,"SHHS_related_other_visits":122,"MESA_MrOS":mesa["coverage"]["cohort_records"]},
            geometry=len(geom),counts={name:counts(mask) for name,mask in [
                ("all",np.ones_like(pm)),("pressure",pm),("thermal",tm),("common",pm&tm),("pressure_only",pm&~tm),("thermal_only",tm&~pm)]},
            common_known_starts_sha256=array_sha(geom[pm&tm&(target>=0)],"<i8"),
            common_targets_sha256=array_sha(target[pm&tm&(target>=0)],"i1"),
            input_npz_sha256=sha(fp))
        write(out/(rid+".json"),receipt)
        print(rid,receipt["counts"]["common"],flush=True)
    write(out/"inputs_summary.json",dict(protocol_sha256=sha(args.protocol),gate_sha256=sha(args.gate),
          mesa_mros_gate_sha256=sha(mesa_file),roster_sha256=sha(args.roster),source_catalog_sha256=sha(catalog),
          source_events_sha256=sha(event_file),reader_sha256=sha(ds/"scripts/qc_isleeps.py"),builder_sha256=sha(Path(__file__)),
          records=[load(out/(rid+".json")) for rid in ids]))


if __name__=="__main__":
    main()

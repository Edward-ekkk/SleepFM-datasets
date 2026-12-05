"""Streaming EDF/XLSX verification for the prospectively fixed 95-night extension."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def arrsha(x,dtype):
    return hashlib.sha256(np.asarray(x,dtype=dtype).tobytes()).hexdigest()


def jsonread(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    raw=(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf8")
    tmp=path.with_suffix(".tmp")
    tmp.write_bytes(raw); tmp.replace(path)


def check(cond,msg):
    if not cond:
        raise ValueError(msg)


def iterjsonl(path):
    with path.open(encoding="utf8") as f:
        yield from map(json.loads,f)


class SourceReader:
    def __init__(self,ds,raw,roster_file):
        self.ds=ds.resolve(); self.raw=raw.resolve()
        self.roster=jsonread(roster_file)
        cat=self.ds/"catalog/records_isleeps_combined.jsonl"
        registry=self.ds/"experiment_ready/registry.jsonl"
        eventfile=self.ds/"experiment_ready/evidence/source_events.jsonl"
        check(sha(cat)==self.roster["catalog_sha256"] and sha(registry)==self.roster["native_registry_sha256"]
            and sha(eventfile)==self.roster["audited_native_events_sha256"],"source catalogs changed")
        sys.path[:0]=[str(self.ds/"scripts"),str(self.ds)]
        import qc_isleeps
        from experiment_ready import prepare,common
        self.qc=qc_isleeps; self.prepare=prepare; self.common=common
        self.cat={r["record_id"]:r for r in iterjsonl(cat)}
        self.registry={r["record_id"]:r for r in iterjsonl(registry) if r["dataset_id"]=="isleeps_combined"}
        self.events=defaultdict(list)
        for r in iterjsonl(eventfile):
            if r["dataset_id"]=="isleeps_combined":
                self.events[r["record_id"]].append(r)
        self.mesa=jsonread(self.ds/"experiment_ready/evidence/mesa_mros_duplicate_screen.json")

    def prepare_row(self,row,with_arrays=False):
        rid=row["record_id"]
        source=self.cat[rid]
        edf=self.raw/(rid+".edf"); book=self.raw/(rid+".xlsx")
        note={"record_id":rid,"native_registry":row["source_technical_registry_present"],
              "canonical_id":row["canonical_id"],"MESA_MrOS_record_gate":row["MESA_MrOS_record_gate"],
              "EDF_sha256":sha(edf),"XLSX_sha256":sha(book)}
        check(note["EDF_sha256"]==row["publisher_EDF_SHA256"] and note["XLSX_sha256"]==row["publisher_XLSX_SHA256"],"original payload identity")
        qc=self.qc
        layout=qc.edf_layout(edf)
        by_name={c["name"]:c for c in layout["channels"]}
        full=source["full_signal_qc"]
        qmap={c["name"]:c for c in full["channels"]}
        map4=source["four_channel_mapping"]
        flow_names=["Pressure Flow","Flow Th"]
        note.update(duration_s=layout["duration"],source_channels={k:v for k,v in map4.items()},
            flow={k:{"present":k in qmap,"native_hz":qmap[k]["sampling_hz"] if k in qmap else None,
                     "constant":qmap[k]["all_constant"] if k in qmap else None,
                     "whole_digital_sha256":qmap[k]["digital_samples_sha256"] if k in qmap else None} for k in flow_names},
            source_adapter_issues=row["original_adapter_issues"])
        stops=[]
        if row["canonical_id"]!=rid or row["MESA_MrOS_record_gate"]=="DUPLICATE_ALIAS":
            stops.append("published_duplicate_alias")
        if row["MESA_MrOS_record_gate"]!="PASS":
            stops.append("MESA_MrOS_gate_"+row["MESA_MrOS_record_gate"])
        if not row["source_technical_registry_present"]:
            stops.append("no_admitted_native_manual_event_plan")
        if any(name not in qmap or qmap[name]["all_constant"] for name in flow_names):
            stops.append("required_paired_airflow_missing_or_whole_night_constant")
        if stops:
            note.update(status="held",reasons=stops)
            return note,None

        registry=self.registry[rid]
        sigfile=self.ds/registry["signal_npz_path"]; planfile=self.ds/registry["plan_path"]
        check(sha(sigfile)==row["source_registered_signal_SHA256"] and sha(planfile)==row["source_registered_plan_SHA256"],"native reader hash")
        note.update(registered_thermal_signal_sha256=row["source_registered_signal_SHA256"],registered_thermal_plan_sha256=row["source_registered_plan_SHA256"])
        with np.load(sigfile,allow_pickle=False) as npz:
            old=npz["x"]; valid_old=npz["signal_valid_1s"]; evt_old=npz["event"]; sleep_old=npz["sleep"]
        n=int(layout["duration"])
        check(old.shape==(4,n*32) and n==layout["duration"],"full-night EDF length")
        labels=qc.parse_labels(book,layout)
        label_by_row={ev["source_row"]:ev for ev in labels["event_rows"]}
        audit_ev=self.events[rid]
        check(set(label_by_row)=={e["source_row"] for e in audit_ev} and all(e["source_label_sha256"]==note["XLSX_sha256"]
            and e["event_name"]==label_by_row[e["source_row"]]["event_name"] for e in audit_ev),"raw worksheet clock and event row identity")
        rawlabels,_=qc.raster_labels(labels,n)
        note.update(source_clock_offset_s=labels["sleep_profile_to_edf_start_offset_seconds"],
                    raw_flow_sheet_minus_stage_sheet_s=labels["flow_anchor_minus_sleep_anchor_seconds"],
                    native_positive_events=sum(int(e["apnea_hypopnea_positive"]) for e in audit_ev),
                    native_event_types=dict(Counter(e["event_name"] for e in audit_ev)))
        native=qc.selected_channel_map(layout)
        check(all(native[k] is not None and layout["channels"][native[k]]["name"]==v for k,v in map4.items()),"physical companion mapping")
        thermal,_=qc.extract32(edf,layout,native,n,full)
        pp,_=qc.extract32(edf,layout,{"Flow":by_name["Pressure Flow"]["index"]},n,full)
        pressure=thermal.copy(); pressure[0]=pp[0]; del pp
        pvalid,_=qc.signal_mask(pressure); tvalid,_=qc.signal_mask(thermal)
        check(np.array_equal(tvalid,valid_old),"source thermal quality replay")
        tnorm,_=qc.normalize(thermal,tvalid); pnorm,_=qc.normalize(pressure,pvalid)
        check(np.array_equal(tnorm,old),"registered thermal source exact")
        check(np.array_equal(rawlabels["event"][tvalid],evt_old[tvalid]) and
            np.array_equal(rawlabels["sleep"][tvalid],sleep_old[tvalid]),"raw source known-label mask reproduction")
        geom=np.arange(900,n-900-80+1,10,dtype="i8")
        tm=np.isin(geom,self.common.strict_starts(tvalid,tnorm)[0])
        pm=np.isin(geom,self.common.strict_starts(pvalid,pnorm)[0])
        positive,unc,_,_=self.prepare.source_rasters(registry,audit_ev,n*32)
        target=self.common.make_targets(geom,positive,rawlabels["event"]>=0,rawlabels["sleep"],precise_unknown_samples=unc)["respiratory_target"]
        marked=self.common.exact_binary_targets(positive,geom)
        with np.load(planfile,allow_pickle=False) as z:
            check(np.array_equal(geom[tm],z["input_starts_seconds"]) and np.array_equal(target[tm],z["respiratory_target"]),
                  "published thermal known/unknown grid and class labels")
        check(np.array_equal(marked[target>=0],target[target>=0]),"raw positive labels")
        # The paired tensors always use the same three companion channels from the native reference.
        # pnorm supplies only the pressure flow; its other channels never enter this comparison.
        joined=tm&pm&(target>=0)
        def counts(mask):
            return {"valid":int(mask.sum()),"known":int(np.sum(mask&(target>=0))),"positive":int(np.sum(mask&(target==1))),
                    "negative":int(np.sum(mask&(target==0))),"unknown":int(np.sum(mask&(target<0))),
                    "native_marked_positive":int(np.sum(mask&(marked==1)))}
        note.update(status="source_verified" if joined.any() else "no_common_known_center",reasons=[],counts={k:counts(m) for k,m in
            [("all",np.ones_like(pm)),("pressure",pm),("thermal",tm),("common",pm&tm),("pressure_only",pm&~tm),("thermal_only",tm&~pm)]},
            common_starts_sha256=arrsha(geom[joined],"<i8"),common_targets_sha256=arrsha(target[joined],"i1"),
            normalized_pressure_sha256=arrsha(pnorm[0],"<f4"),normalized_thermal_sha256=arrsha(tnorm[0],"<f4"),
            unchanged_companions_sha256=arrsha(tnorm[1:],"<f4"),thermal_window_coverage=float(tm.mean()),
            native_thermal_inputs_and_plan_reproduced=True)
        return note,(tnorm,pnorm[0],geom[joined],target[joined]) if with_arrays else None


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["dataset","raw","roster","output"]:
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    src=SourceReader(a.dataset,a.raw,a.roster); out=a.output
    out.mkdir(exist_ok=True,parents=True)
    result=[]
    for row in src.roster["records"]:
        rid=row["record_id"]
        try:
            rec,_=src.prepare_row(row)
        except (ValueError,FileNotFoundError,KeyError) as err:
            rec={"record_id":rid,"status":"reader_check_failed","reason":str(err)}
        save(out/(rid+".json"),rec); result.append(rec)
        print(rid,rec["status"],flush=True)
    save(out/"native_summary.json",{"fixed_roster_sha256":sha(a.roster),"reader_sha256":sha(Path(__file__)),
        "stage":"source and MESA/MrOS checks only; SHHS gate and inference are separate",
        "fixed_denominator":len(result),"status_counts":dict(Counter(r["status"] for r in result)),"records":result})


if __name__=="__main__":
    main()

"""Evaluate each real Athens airflow view on its own QC-valid windows and its own four-channel normalization."""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

PROTOCOL = "5f99cede2dce1a775f7ba0c64787eb59e0cd46c75b281e46e389fe3e5250f8aa"
ROSTER = "231cafaa134e759935be2b218e06989561943bef26a4467ece06cdd67748f81f"
RUNTIME = "85149f8754f5074b36e210bfc33d33e47fe9bbde26935f93fed0e113a03dcc21"
COMMON = "c1e455001e530b3150d2fe094ecf2b483537e9a4345843125a7f70279869fb89"
ADAPTER = "f71f78de6b31c48360b992ddb8c5d07a9ab94586cc18cfd1128a2782e3623a13"
MODES = ("Pressure","Thermistor")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as stream:
        h=hashlib.sha256()
        for block in iter(lambda:stream.read(1 << 20),b""):
            h.update(block)
        return h.hexdigest()


def logical(a, dtype):
    return hashlib.sha256(np.asarray(a,dtype=dtype).tobytes()).hexdigest()


def member_sha(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",",":")).encode()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path, content):
    temp=path.with_suffix(path.suffix+".tmp")
    path.parent.mkdir(parents=True,exist_ok=True)
    with temp.open("wb") as stream:
        if isinstance(content,dict) and path.suffix==".json":
            stream.write((json.dumps(content,indent=2,allow_nan=False)+"\n").encode())
        elif isinstance(content,dict):
            np.savez_compressed(stream,**content)
        else:
            np.save(stream,content,allow_pickle=False)
    os.replace(temp,path)


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    code=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(code)
    return code


def get_native(row, reg, mode, paired, qcdirs):
    rid=row["record_id"]
    options=[paired/"edge"/rid/mode]
    if mode=="Thermistor":
        options.append(paired/"thermal"/rid)
    options.extend(q/rid for q in qcdirs)
    for folder in options:
        path=folder/"native_validation.json"
        if not path.is_file():
            continue
        m=load(path)
        if (m.get("record_id")!=rid or m.get("flow_modality")!=mode or m.get("audit_script_sha256")!=row["native_adapter"]
                or m.get("source_files")!=reg["source_files"]):
            continue
        artifacts=m["derived_payload_sha256"]
        if mode==row["registered_flow"] and artifacts["signal_samples32.npy"]!=row["native_cache_sha256"]:
            continue
        require(m["all_official_MD5_and_sizes_pass"] and m["independent_pyedflib_probe_pass"]
                and not m["automatically_cleaned_RML_used_as_gold"] and m["manual_reference"]=="original_APNEA_RML",
                "original checked inputs and human reference")
        require(all(s["EDF_RML_absolute_start_equal"] for s in m["segments"])
                and (m["all_segment_clocks_exact_contiguous"] or m.get("all_observed_segment_starts_equal_original_RML")),
                "absolute annotation clock")
        require(all([ch["canonical_channel"] for ch in seg]==["Flow","SpO2","Thor","Abdo"] and
                    seg[0]["transducer"]==mode for seg in m["channels_by_segment"]),"native sensor selection")
        return folder,m
    return None


def prepare_labels(a,r,reg,native,common):
    rid=r["record_id"]
    folder,meta=native
    path=folder/"event_masks32.npz"
    require(sha(path)==meta["derived_payload_sha256"][path.name],"native annotation masks")
    with np.load(path,allow_pickle=False) as z:
        known=z["known"].astype(bool)
        positive=z["positive"]
    seconds=len(known)//32
    require(len(known)==seconds*32 and seconds==int(meta["duration_seconds"]),"original label duration")
    starts=np.arange(900,seconds-900-80+1,10,dtype=np.int64)
    y=common.make_targets(starts,positive,known.reshape(-1,32).all(1),np.full(seconds,-1,np.int8),
                          precise_unknown_samples=~known)["respiratory_target"]
    marked=common.exact_binary_targets(positive,starts)
    require(np.array_equal(y[y>=0],marked[y>=0]),"known positive centering")
    plan_path=a.dataset_root/reg["plan_path"]
    require(sha(plan_path)==r["source_plan_sha256"],"registered supervision")
    with np.load(plan_path,allow_pickle=False) as z:
        old=z["input_starts_seconds"]
        pos=np.searchsorted(starts,old)
        require(np.array_equal(starts[pos],old) and np.array_equal(y[pos],z["v0_respiratory_target"])
                and np.array_equal(y[pos]>=0,z["v0_center_event_all_known"]),"registered native labels")
    bundle={"starts":starts,"targets":y,"marked":marked}
    private=a.output/"private"/rid/"labels.npz"
    write(private,bundle)
    return {"record_id":rid,"person_group_id":r["person_group_id"],"source_members_sha256":r["source_members_sha256"],
            "source_signal_sha256":r["source_signal_sha256"],"source_plan_sha256":r["source_plan_sha256"],
            "native_reference":r["source_reference"],"record_seconds":seconds,"geometric_centers":len(y),
            "known_geometric_centers":int((y>=0).sum()),"known_positive_geometric":int((y==1).sum()),
            "marked_positive_geometric_including_unknown":int(marked.sum()),"original_event_masks_sha256":sha(path),
            "private_labels_sha256":sha(private),"reference_positive_vector_sha256":logical(positive,"u1"),
            "reference_known_vector_sha256":logical(known,"u1"),"targets_int8_sha256":logical(y,"i1"),
            "protocol_sha256":PROTOCOL}


def inputs(a,r,reg,mode,scope,source,common,adapter):
    rid=r["record_id"]
    private=a.output/"private"/rid
    with np.load(private/"labels.npz",allow_pickle=False) as z:
        starts,y=z["starts"],z["targets"]
    require(logical(y,"i1")==scope["targets_int8_sha256"],"private scope")
    folder,meta=source
    masks=folder/"event_masks32.npz"
    require(sha(masks)==meta["derived_payload_sha256"][masks.name],"alternative original labels")
    # NPZ byte hashes can differ across writers even when native sample clocks are identical.
    with np.load(masks,allow_pickle=False) as z:
        require(logical(z["known"],"u1")==scope["reference_known_vector_sha256"]
                and logical(z["positive"],"u1")==scope["reference_positive_vector_sha256"],"same source reference across views")
    if mode==r["registered_flow"]:
        original=a.dataset_root/reg["signal_path"]
        require(sha(original)==r["source_signal_sha256"],"registered native model input")
        with np.load(original,allow_pickle=False) as z:
            x,valid=z["x"],z["signal_valid_1s"]
        source_input_sha=r["native_cache_sha256"]
    else:
        x_path=folder/"signal_samples32.npy"
        v_path=folder/"signal_valid32.npy"
        for path in (x_path,v_path):
            require(sha(path)==meta["derived_payload_sha256"][path.name],"native view waveform/mask bytes")
        physical,mask=np.load(x_path,allow_pickle=False),np.load(v_path,allow_pickle=False)
        x,valid,_=adapter.normalization(physical,mask)
        source_input_sha=meta["derived_payload_sha256"][x_path.name]
        write(private/(mode+".npy"),x)
    all_valid,_=common.strict_starts(valid,x)
    passed=np.isin(starts,all_valid)
    require(np.array_equal(starts[passed],all_valid),"view's own quality mask")
    if mode==r["registered_flow"]:
        with np.load(a.dataset_root/reg["plan_path"],allow_pickle=False) as z:
            require(np.array_equal(all_valid,z["input_starts_seconds"]),"native plan availability")
    known=passed&(y>=0)
    selected=starts[known]
    constant=np.array([np.all(x[0,int(s)*32:(int(s)+80)*32] == x[0,int(s)*32]) for s in selected],dtype=bool)
    out=private/(mode+".plan.npz")
    write(out,{"valid":passed,"eligible_starts":selected,"eligible_targets":y[known],"constant":constant})
    return {"record_id":rid,"mode":mode,"registered_modality":r["registered_flow"],"source_members_sha256":r["source_members_sha256"],
            "source_native_sha256":source_input_sha,"native_mask_sha256":meta["derived_payload_sha256"]["signal_valid32.npy"],
            "native_validation_sha256":sha(folder/"native_validation.json"),"targets_int8_sha256":scope["targets_int8_sha256"],
            "per_channel_normalized_sha256":[logical(ch,"<f4") for ch in x],
            "physical_companion_segment_fingerprints_sha256":member_sha([[v["digital_int16_sha256"] for v in seg[1:]] for seg in meta["channels_by_segment"]]),
            "normalized_four_channels_float32le_sha256":logical(x,"<f4"),"view_plan_sha256":sha(out),
            "strict_signal_valid_windows":len(all_valid),"strict_known_windows":int(known.sum()),
            "strict_known_positive":int((y[known]==1).sum()),"known_positive_no_valid_context":int(((y==1)&~passed).sum()),
            "exact_constant_flow_on_known_contexts":int(constant.sum()),"known_positive_on_constant_flow":int(np.sum(y[known][constant]==1)),
            "strict_known_starts_sha256":logical(selected,"<i8"),"protocol_sha256":PROTOCOL}


def score(a,r,reg,mode,expo,scope,g,gate_digest,mod,predict):
    rid=r["record_id"]
    require(g["release_for_frozen_inference"] and g["fitted_nights_screened"]==6173 and
            g["additional_visits_of_training_people_screened"]==122 and g["fitted_and_extra_unresolved_waveform_alerts"]==0
            and r["native_cache_sha256"]==g["native_cache_sha256"] and r["source_plan_sha256"]==g["plan_sha256"] and
            r["source_signal_sha256"]==g["source_signal_sha256"],"bound waveform training gate")
    private=a.output/"private"/rid
    plan=private/(mode+".plan.npz")
    require(sha(plan)==expo["view_plan_sha256"],"frozen QC windows")
    with np.load(plan,allow_pickle=False) as z:
        starts,y,constant=z["eligible_starts"],z["eligible_targets"],z["constant"]
    probs=np.empty(len(starts),np.float32)
    if len(starts):
        if mode==r["registered_flow"]:
            with np.load(a.dataset_root/reg["signal_path"],allow_pickle=False) as z:
                x=z["x"]
        else:
            x=np.load(private/(mode+".npy"),allow_pickle=False,mmap_mode="r")
        require(logical(x,"<f4")==expo["normalized_four_channels_float32le_sha256"],"actual native four-channel input")
        for start in range(0,len(starts),64):
            use=starts[start:start+64]
            batch=np.stack([x[:,int(s)*32:(int(s)+80)*32] for s in use])
            require(batch.dtype==np.float32 and batch.shape==(len(use),4,2560) and np.isfinite(batch).all(),"strict input")
            probs[start:start+len(use)]=predict(batch)
    require(np.isfinite(probs).all() and np.all((probs>=0)&(probs<=1)),"probability validity")
    classified=probs>=mod.THRESHOLD
    def stats(use):
        return mod.metric(np.bincount(2*y[use].astype(np.int64)+classified[use],minlength=4))
    full=stats(np.ones(len(y),bool))
    require(full["positive_windows"]==expo["strict_known_positive"] and full["windows"]==expo["strict_known_windows"],
            "scorable denominator")
    prediction=private/(mode+".predictions.npz")
    write(prediction,{"starts":starts,"y":y,"p":probs,"constant":constant})
    return {"record_id":rid,"person_group_id":r["person_group_id"],"mode":mode,
            "status":"SCORED" if len(y) else "RELEASED_ZERO_KNOWN_OUTPUT","known_positive_geometric":scope["known_positive_geometric"],
            "strict_known_positive":expo["strict_known_positive"],"known_positive_no_valid_context":expo["known_positive_no_valid_context"],
            "known_positive_detected":full["tp"],"conditional_recall":full["sensitivity"],
            "detected_over_all_known_positive":full["tp"]/scope["known_positive_geometric"] if scope["known_positive_geometric"] else None,
            "metrics":full,"constant_flow_metrics":stats(constant),"varying_flow_metrics":stats(~constant),
            "probability_f32le_sha256":logical(probs,"<f4"),"private_prediction_file_sha256":sha(prediction),
            "gate_snapshot_sha256":gate_digest,"source_signal_sha256":r["source_signal_sha256"],"source_members_sha256":r["source_members_sha256"],
            "view_plan_sha256":expo["view_plan_sha256"],"normalized_input_sha256":expo["normalized_four_channels_float32le_sha256"],
            "checkpoint_sha256":mod.CHECKPOINT,"threshold":mod.THRESHOLD,"protocol_sha256":PROTOCOL}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["protocol","roster","dataset-root","source-code","qc-root","paired","gate","frozen-runtime","model","output"]:
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--until-epoch",type=int,default=0)
    p.add_argument("--limit",type=int)
    a=p.parse_args()
    require(sha(a.protocol)==PROTOCOL and sha(a.roster)==ROSTER and sha(a.frozen_runtime)==RUNTIME,"frozen study bindings")
    a.output.mkdir(exist_ok=True,parents=True)
    lock=(a.output/"worker.lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    common_path=a.source_code/"experiment_ready/common.py"
    adapter_path=a.source_code/"experiment_ready/additional_v1/build_sources.py"
    require(sha(common_path)==COMMON and sha(adapter_path)==ADAPTER,"native transformations")
    sys.path.insert(0,str(a.source_code))
    from experiment_ready import common
    adapter=module(adapter_path,"athens_raw_adapter")
    mod=module(a.frozen_runtime,"athens_frozen")
    sources=load(a.roster)["records"]
    require(len(sources)==270 and len({r["record_id"] for r in sources})==270,"frozen roster")
    reg={}
    for batch in sorted({r["batch"] for r in sources}):
        rows=[json.loads(l) for l in (a.dataset_root/"experiment_ready"/batch/"registry.jsonl").read_bytes().splitlines()]
        reg.update({(batch,k["record_id"]):k for k in rows})
    qcdirs=sorted(a.qc_root.glob("PSG_AUDIO*"))
    predict=None
    while True:
        gbytes=a.gate.read_bytes()
        gate=json.loads(gbytes)
        require(gate["inputs"]["manifest_sha256"]==mod.TRAIN_MANIFEST,"training manifest")
        gs={g["record_id"]:g for g in gate["records"]}
        require(set(gs)=={r["record_id"] for r in sources},"training gate roster")
        gdigest=hashlib.sha256(gbytes).hexdigest()
        completed=0
        for r in sources[:a.limit]:
            if a.until_epoch and time.time()>=a.until_epoch:
                break
            rid=r["record_id"]
            registered=reg[r["batch"],rid]
            require(registered["signal_sha256"]==r["source_signal_sha256"] and
                    registered["plan_sha256"]==r["source_plan_sha256"] and member_sha(registered["source_files"])==r["source_members_sha256"],
                    "roster source files "+rid)
            rowdir=a.output/"receipts"/rid
            scope_path=rowdir/"scope.json"
            modes=(r["registered_flow"],next(s for s in MODES if s!=r["registered_flow"]))
            if not scope_path.is_file():
                source=get_native(r,registered,modes[0],a.paired,qcdirs)
                if source is None:
                    source=get_native(r,registered,modes[1],a.paired,qcdirs)
                if source is None:
                    continue
                write(scope_path,prepare_labels(a,r,registered,source,common))
            scope=load(scope_path)
            require(scope["source_members_sha256"]==r["source_members_sha256"] and scope["protocol_sha256"]==PROTOCOL,
                    "cached reference binding")
            for mode in modes:
                exposure=rowdir/(mode+".exposure.json")
                if not exposure.is_file() or "per_channel_normalized_sha256" not in load(exposure):
                    source=get_native(r,registered,mode,a.paired,qcdirs)
                    if source is None:
                        continue
                    write(exposure,inputs(a,r,registered,mode,scope,source,common,adapter))
                expo=load(exposure)
                require(expo["source_members_sha256"]==r["source_members_sha256"] and expo["targets_int8_sha256"]==scope["targets_int8_sha256"],
                        "cached view identity")
                output=rowdir/(mode+".score.json")
                if gs[rid]["release_for_frozen_inference"] and not output.is_file():
                    if predict is None and expo["strict_known_windows"]:
                        predict=mod.init_frozen(a.model)
                    write(output,score(a,r,registered,mode,expo,scope,gs[rid],gdigest,mod,predict))
                    print(rid,mode,"completed",expo["strict_known_windows"],flush=True)
                if output.is_file() or (not gs[rid]["release_for_frozen_inference"] and
                                       gs[rid]["status"].startswith(("HOLD","EXCLUDE","FAILED"))):
                    completed+=1
        write(a.output/"progress.json",{"checked_epoch":int(time.time()),"resolved_view_checks":completed,"full_view_count":2*len(sources)})
        if not a.until_epoch or time.time()>=a.until_epoch or completed==2*len(sources):
            break
        time.sleep(min(45,max(0,a.until_epoch-time.time())))


if __name__=="__main__":
    main()

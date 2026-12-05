"""Score only matched, individually released PSG-Audio nights with the frozen H64."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import time

import numpy as np

def load(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def put(path, value):
    tmp=path.with_suffix(".partial")
    tmp.write_bytes((json.dumps(value,indent=2,allow_nan=False)+"\n").encode())
    os.replace(tmp,path)
def require(value, message):
    if not value:raise ValueError(message)
def module(path):
    spec=importlib.util.spec_from_file_location("paired_h64",path)
    lib=importlib.util.module_from_spec(spec);spec.loader.exec_module(lib);return lib

def score(r, g, prep, a, mod, lib, predict):
    rid=r["record_id"]
    require(g["release_for_frozen_inference"] is True and g["record_key"]=="PSG_AUDIO:"+rid and g["fitted_nights_screened"]==6173
            and g["additional_visits_of_training_people_screened"]==122 and g["fitted_and_extra_unresolved_waveform_alerts"]==0,"training gate")
    require(g["source_signal_sha256"]==r["source_signal_sha256"] and g["native_cache_sha256"]==r["native_cache_sha256"] and g["plan_sha256"]==r["source_plan_sha256"],"gate input identity")
    proof=prep["pair"]
    require(prep["binding"]["roster_sha256"]==sha(a.roster) and proof["record_id"]==rid and
            proof["source_signal_sha256"]==r["source_signal_sha256"] and proof["source_plan_sha256"]==r["source_plan_sha256"],"public source binding")
    require(proof["all_publisher_input_MD5_verified"] and proof["full_same_clock_verified"] and proof["source_physical_companions_and_masks_identical"],"paired source checks")
    private=a.prepared/"inputs"/(rid+".npz")
    require(sha(private)==proof["input_npz_sha256"],"pair archive")
    with np.load(private,allow_pickle=False) as z:
        xp=z["x_pressure"];tf=z["thermal_flow"];starts=z["geometric_starts"];ys=z["targets"]
        pm=z["pressure_valid"];tm=z["thermal_valid"];marked=z["source_marked_positive"]
        require(np.array_equal(starts,np.arange(900,proof["record_seconds"]-900-80+1,10)) and xp.shape==(4,proof["record_seconds"]*32)
                and tf.shape==xp.shape[1:] and ys.shape==starts.shape and np.isin(ys,[-1,0,1]).all(),"clock and labels")
        for name,mask in [("pressure",pm),("thermal",tm)]:
            sec=z[name+"_valid_1s"]; require(sec.dtype==bool and sec.shape==(proof["record_seconds"],),"second mask")
            bad=np.r_[0,np.cumsum(~sec)];require(np.array_equal((bad[starts+80]-bad[starts])==0,mask),"strict mask")
        common=pm&tm&(ys>=0);yy=ys[common]
        require(len(yy)>0 and np.array_equal(ys[ys>=0].astype(bool),marked[ys>=0]),"known targets or empty pair")
        require(len(yy)==proof["counts"]["common"]["known_windows"] and int(yy.sum())==proof["counts"]["common"]["known_positive"],"preflight counts")
        pred=lib.predict_pair(predict,xp,tf,starts[common])
        hashes={k:lib.array_sha(v,"<f4") for k,v in pred.items()}
        data=a.output/"private_predictions"/(rid+".npz")
        with data.with_suffix(".partial").open("wb") as f:
            np.savez_compressed(f,starts=starts[common],y=yy,pressure=pred["pressure"],thermal=pred["thermal"])
        os.replace(data.with_suffix(".partial"),data)
        return {"status":"SCORED","record_id":rid,"person_group_id":r["person_group_id"],"checkpoint_sha256":mod.CHECKPOINT,
                "threshold":mod.THRESHOLD,"registered_reference":r["source_reference"],"registered_flow":r["registered_flow"],
                "source_signal_sha256":r["source_signal_sha256"],"source_plan_sha256":r["source_plan_sha256"],
                "geometric_windows":len(starts),"counts":proof["counts"],"known_geometric":int((ys>=0).sum()),
                "source_marked_geometric":int(marked.sum()),"known_positive_geometric":int((ys==1).sum()),
                "pressure_only_positive":int(np.sum((ys==1)&pm&~tm)),"thermal_only_positive":int(np.sum((ys==1)&tm&~pm)),
                "common_starts_sha256":lib.array_sha(starts[common],"<i8"),"common_targets_sha256":lib.array_sha(yy,"i1"),
                "probability_float32_sha256":hashes,"private_prediction_package_sha256":sha(data),"paired_input_sha256":sha(private),
                "window_metrics":{k:lib.stats(mod,yy,v) for k,v in pred.items()}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["roster","gate","prepared","frozen-runtime","pair-runtime","model","output"]:
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--deadline-epoch",type=int,default=0,help="Continue on newly released nights until this Unix time or all receipts resolve")
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    for folder in ["receipts","private_predictions"]:(a.output/folder).mkdir(exist_ok=True)
    rs=load(a.roster)["records"];require(len(rs)==270 and len({r["record_id"] for r in rs})==270,"frozen roster")
    require(sha(a.pair_runtime)=="f5e880a57143448549a89d38557ec8306b9afdc9c7cad3dfddfa683aa164af13","paired scoring runtime")
    lib=module(a.pair_runtime); mod=lib.runtime(a.frozen_runtime);predict=None
    while True:
        all_done=0
        if a.gate.is_file():
            gate=load(a.gate); indexed={x["record_id"]:x for x in gate["records"]};require(len(indexed)==270,"complete gate roster")
            if "inputs" in gate and "manifest_sha256" in gate["inputs"]:
                require(gate["inputs"]["manifest_sha256"]==mod.TRAIN_MANIFEST,"training manifest")
            for r in rs:
                rid=r["record_id"]; g=indexed[rid]; prep_file=a.prepared/"receipts"/(rid+".json")
                if not g.get("release_for_frozen_inference"):
                    continue
                if not prep_file.is_file():continue
                prep=load(prep_file)
                if prep["status"]!="PAIR_READY":continue
                out=a.output/"receipts"/(rid+".json")
                if out.is_file():
                    past=load(out)
                    require(past["source_signal_sha256"]==r["source_signal_sha256"] and past["status"]=="SCORED" and
                            past.get("code_sha256")==sha(Path(__file__)),"existing scored receipt")
                    all_done+=1;continue
                if a.deadline_epoch and time.time()>=a.deadline_epoch:break
                if predict is None:predict=mod.init_frozen(a.model)
                try:
                    result=score(r,g,prep,a,mod,lib,predict)
                except Exception as e:
                    print(rid,"SCORING_HOLD",repr(e),flush=True)
                    raise
                result["gate_snapshot_sha256"]=sha(a.gate);result["code_sha256"]=sha(Path(__file__))
                put(out,result);all_done+=1;print(rid,result["status"],result["counts"]["common"]["known_windows"],flush=True)
            put(a.output/"progress.json",{"scored":all_done,"roster":len(rs),"checked_epoch":int(time.time())})
        if not a.deadline_epoch or time.time()>=a.deadline_epoch:break
        if a.gate.is_file() and len(list((a.prepared/"receipts").glob("*.json")))==len(rs) and all(
             bool(x.get("release_for_frozen_inference")) or x.get("status","").upper().startswith(("HOLD","EXCLUDE","FAILED"))
             for x in indexed.values()):
            break
        time.sleep(min(35,max(0,a.deadline_epoch-time.time())))
if __name__=="__main__":
    main()

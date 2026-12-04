"""Exploratory repeat within the two PSG-Audio nights fixed in the original 17-night roster."""

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np


def load(path):
    return json.loads(path.read_bytes())


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ["inputs","source-root","model-root","roster","prior","gate","frozen-reader","apsaa-reader","output"]:
        parser.add_argument("--"+arg,required=True,type=Path)
    args=parser.parse_args()
    spec=importlib.util.spec_from_file_location("paired_primary",args.apsaa_reader)
    pair=importlib.util.module_from_spec(spec); spec.loader.exec_module(pair)
    mod=pair.runtime(args.frozen_reader)
    first=load(args.prior); gate=load(args.gate); roster=load(args.roster)
    require(first["manifest_sha256"]==pair.sha(args.roster) and first["frozen_checkpoint_sha256"]==mod.CHECKPOINT and
         first["threshold"]==mod.THRESHOLD and first["evaluation_code_sha256"]==pair.sha(args.frozen_reader),"prior frozen run")
    require(gate["status"]=="COMPLETE" and gate["error_references"]==0 and gate["scope"]["fitted_nights"]==6173
            and gate["inputs"]["manifest_sha256"]==mod.TRAIN_MANIFEST,"previous fitted gate")
    ids=["00001611-100507","00001693-100507"]
    candidates={r["record_id"]:r for r in roster["records"] if r["dataset_id"]=="PSG_AUDIO"}
    require(sorted(candidates)==ids,"second-site fixed roster")
    first_by_id={r["record_key"]:r for r in first["records"]}
    gate_for={r["record_key"]:r for r in gate["records"]}
    predict=mod.init_frozen(args.model_root)
    rows=[]; pooled=[]
    for rid in ids:
        row=candidates[rid]; key=row["record_key"]; previous=first_by_id[key]; g=gate_for[key]
        require(g["fitted_nights_screened"]==6173 and g["release_for_frozen_inference"] is True and
                g["source_signal_sha256"]==row["source_signal_sha256"] and previous["status"]=="scored",
                "waveform gate "+rid)
        fp=args.inputs/(rid+".npz"); proof=load(fp.with_suffix(".json"))
        require(proof["record_id"]==rid and proof["source_signal_sha256"]==row["source_signal_sha256"] and
             proof["source_plan_sha256"]==row["source_plan_sha256"] and proof["same_manual_reference"]==row["selected_reference"]
             and proof["input_npz_sha256"]==pair.sha(fp),"paired source identity "+rid)
        require(proof["full_same_clock_verified"] and proof["all_publisher_input_MD5_verified"] and
                proof["source_physical_companions_and_masks_identical"],"original acquisition identity "+rid)
        old,old_known,old_y,old_valid,_=mod.open_native(args.source_root,row)
        with np.load(fp,allow_pickle=False) as a:
            starts=a["geometric_starts"]; yy=a["targets"]; pm=a["pressure_valid"]; tm=a["thermal_valid"]
            pressure=a["x_pressure"]; thermal=a["thermal_flow"]; marked=a["source_marked_positive"]
            require(pressure.shape==(4,row["record_duration_seconds"]*32) and thermal.shape==pressure.shape[1:],
                    "signal shape")
            require(np.array_equal(starts,np.arange(900,row["record_duration_seconds"]-900-80+1,10))
                and yy.shape==starts.shape and np.isin(yy,[-1,0,1]).all(),"geometry or target")
            known=yy>=0; pk=pm&known; tk=tm&known; common=pk&tk
            require(np.array_equal(marked[known],yy[known]),"scored target versus source annotation")
            require(np.array_equal(starts[pm],old_valid) and np.array_equal(starts[pk],old_known) and
                    np.array_equal(yy[pk],old_y),"pressure adapter plan mismatch "+rid)
            with np.load(args.source_root/row["signal_path"],allow_pickle=False) as original:
                require(np.array_equal(pressure,original["x"],equal_nan=True),"pressure array mismatch "+rid)
            for name,mask in [("pressure",pm),("thermal",tm)]:
                sec=a[name+"_valid_1s"]
                require(sec.shape==(row["record_duration_seconds"],) and sec.dtype==bool,"one-second mask")
                bad=np.r_[0,np.cumsum(~sec)]
                require(np.array_equal(bad[starts+80]==bad[starts],mask),"strict quality "+name)
            # Reproduce the old probability hash on its exact original batch boundaries.
            reference_prob=[]
            for begin in range(0,len(old),64):
                batch=np.stack([old[i][0] for i in range(begin,min(begin+64,len(old)))])
                reference_prob.append(predict(batch))
            reference_prob=np.concatenate(reference_prob)
            baseline_sha=pair.array_sha(reference_prob,"<f4")
            require(baseline_sha==previous["prediction_probability_float32_sha256"],"previous full pressure predictions "+rid)
            old.close()
            observed={"record_id":rid,"gate_released":True,"source_signal_sha256":row["source_signal_sha256"],
               "pair_input_sha256":proof["input_npz_sha256"],"native_reference":proof["same_manual_reference"],
               "pressure_plan_and_input_reproduced":True,"prior_pressure_predict_sha256":baseline_sha,
               "pressure_original_center_labels_sha256":pair.array_sha(old_y,"i1"),"geometric_windows":len(starts)}
            for mode,valid in [("pressure",pm),("thermal",tm),("common",pm&tm)]:
                observed[mode+"_valid_windows"]=int(valid.sum())
                observed[mode+"_known_windows"]=int(np.sum(valid&known))
                observed[mode+"_positive_windows"]=int(np.sum(valid&(yy==1)))
            if common.any():
                target=yy[common]
                pr=pair.predict_pair(predict,pressure,thermal,starts[common])
                joined=np.searchsorted(starts[pk],starts[common])
                matched_base=reference_prob[joined]
                # Changing batch composition can cause small BF16 roundoff. Expose it explicitly.
                observed["pressure_common_repredicted_max_abs_delta"]=float(np.max(np.abs(pr["pressure"]-matched_base)))
                observed["pressure_common_repredicted_decision_disagreements"]=int(np.sum((pr["pressure"]>=mod.THRESHOLD)!=(matched_base>=mod.THRESHOLD)))
                observed["status"]="paired_scored"
                observed["known_positive_class_available"]=bool(target.any())
                observed["metrics"]={s:pair.stats(mod,target,pr[s]) for s in pair.SENSORS}
                observed["delta_pressure_minus_thermal"]=pair.delta(observed["metrics"]["pressure"],observed["metrics"]["thermal"])
                observed["prediction_sha256"]={s:pair.array_sha(pr[s],"<f4") for s in pair.SENSORS}
                observed["common_starts_sha256"]=pair.array_sha(starts[common],"<i8")
                observed["common_targets_sha256"]=pair.array_sha(target,"i1")
                pooled.append((target,pr))
            else:
                observed["status"]="no_common_scorable_window"
            rows.append(observed)
            print(rid,observed["status"],observed["common_known_windows"],flush=True)
    result={"schema":"psg_audio_fixed_two_night_paired_v1","status":"finished","exploratory":True,
      "frozen_checkpoint_sha256":mod.CHECKPOINT,"model_threshold":mod.THRESHOLD,
      "runtime_sha256":pair.sha(args.frozen_reader),"paired_reader_sha256":pair.sha(args.apsaa_reader),
      "scoring_script_sha256":pair.sha(Path(__file__)),"prior_inference_sha256":pair.sha(args.prior),
      "overlap_release_sha256":pair.sha(args.gate),"roster_sha256":pair.sha(args.roster),
      "records":rows,"roster_nights":len(rows),"scored_nights":len(pooled),"source":"https://doi.org/10.11922/sciencedb.00345",
      "interpretation":"Same-night 100 Hz selected nasal pressure versus 100 Hz oronasal thermal; SpO2/effort companions held to the original pressure view. Exact source-specific RML target clock and original quality masks. Conditional performance only on jointly eligible windows; the second site's two nights were selected from the pre-existing medium-coverage cohort. No population confidence interval."}
    if pooled:
        ty=np.concatenate([y for y,_ in pooled])
        result["pooled_common_window_metrics"]={s:pair.stats(mod,ty,np.concatenate([p[s] for _,p in pooled])) for s in pair.SENSORS}
        result["pooled_delta_pressure_minus_thermal"]=pair.delta(result["pooled_common_window_metrics"]["pressure"],result["pooled_common_window_metrics"]["thermal"])
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")


if __name__=="__main__":
    main()

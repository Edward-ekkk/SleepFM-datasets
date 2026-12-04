"""Evaluate paired nasal pressure and thermal flow on the same APSAA windows."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np


RUNTIME = "85149f8754f5074b36e210bfc33d33e47fe9bbde26935f93fed0e113a03dcc21"
SENSORS = ("pressure", "thermal")
SCORES = ("positive_f1", "sensitivity", "average_precision")


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def array_sha(a, dtype):
    return hashlib.sha256(np.asarray(a, dtype=dtype).tobytes()).hexdigest()


def runtime(path):
    require(sha(path) == RUNTIME, "frozen evaluation runtime mismatch")
    spec = importlib.util.spec_from_file_location("sleepfm_round276", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def delta(p, t):
    return {key: (p[key]-t[key]) if p[key] is not None and t[key] is not None else None for key in SCORES}


def predict_pair(predict, pressure_input, thermal_flow, starts):
    result = {s: [] for s in SENSORS}
    for begin in range(0, len(starts), 64):
        ix = starts[begin:begin+64, None]*32 + np.arange(2560)
        p = np.moveaxis(pressure_input[:, ix], 0, 1)
        t = p.copy()
        t[:, 0, :] = thermal_flow[ix]
        require(p.dtype == t.dtype == np.float32 and np.isfinite(p).all() and np.isfinite(t).all(), "invalid model input")
        for key, x in [("pressure", p), ("thermal", t)]:
            y = predict(x)
            require(y.shape == (len(ix),) and np.isfinite(y).all(), "invalid output")
            result[key].append(y)
    return {key: np.concatenate(probs) if probs else np.empty(0, dtype="f4") for key, probs in result.items()}


def stats(mod, labels, scores):
    pred = scores >= mod.THRESHOLD
    counts = np.bincount(2*labels.astype("int64")+pred, minlength=4)
    m = mod.metric(counts)
    m["average_precision"] = mod.average_precision(labels, scores)
    return m


def paired_intervals(mod, runs, draws, seed):
    n = len(runs)
    if n < 2:
        return None
    rng = np.random.default_rng(seed)
    weights = np.stack([np.bincount(ids, minlength=n) for ids in rng.integers(0,n,(draws,n))])
    metrics = {}
    for key in SENSORS:
        cm = np.stack([np.bincount(2*y.astype(int)+(probs[key]>=mod.THRESHOLD), minlength=4) for y,probs in runs])
        sampled = weights @ cm
        tn, fp, fn, tp = sampled.T
        with np.errstate(invalid="ignore", divide="ignore"):
            f1 = 2*tp/(2*tp+fp+fn)
            recall = tp/(tp+fn)
        thresholds = np.unique(np.concatenate([probs[key] for _,probs in runs]))
        counts = np.zeros((n,len(thresholds)),dtype=float)
        positives = np.zeros_like(counts)
        for i,(y,probs) in enumerate(runs):
            ranks=len(thresholds)-1-np.searchsorted(thresholds,probs[key])
            np.add.at(counts[i],ranks,1)
            np.add.at(positives[i],ranks,y)
        ap=[]
        for start in range(0,draws,64):
            w=weights[start:start+64]
            pos=w@positives
            pcum=np.cumsum(pos,axis=1)
            total=np.cumsum(w@counts,axis=1)
            precision=np.divide(pcum,total,out=np.zeros_like(total),where=total>0)
            with np.errstate(invalid="ignore",divide="ignore"):
                ap.extend((np.sum(precision*pos,axis=1)/pcum[:,-1]).tolist())
        metrics[key]={"positive_f1":f1,"sensitivity":recall,"average_precision":np.array(ap)}
    metrics["pressure_minus_thermal"]={k:metrics["pressure"][k]-metrics["thermal"][k] for k in SCORES}
    def ci(a):
        finite=a[np.isfinite(a)]
        return {"defined_draws":len(finite),"interval":np.percentile(finite,[2.5,97.5]).tolist() if len(finite) else None}
    return {key:{k:ci(a) for k,a in metric.items()} for key,metric in metrics.items()}


def load_gate(path, mod, roster):
    gate=load(path)
    require(gate["inputs"]["manifest_sha256"]==mod.TRAIN_MANIFEST and gate["scope"]["fitted_nights"]==6173
        and gate["scope"]["fitted_people"]==4316 and gate["error_references"]==0,"training overlap evidence")
    require(gate["status"]=="COMPLETE","incomplete gate")
    rows={r["record_key"].split(":",1)[-1]:r for r in gate["records"]}
    require(len(rows)==len(gate["records"]) and set(rows)<=set(roster),"duplicate or unknown query")
    for rid,g in rows.items():
        require(g["record_key"]=="APSAA:"+rid and g["source_signal_sha256"]==roster[rid]["signal_sha256"]
            and isinstance(g["release_for_frozen_inference"],bool),"mismatched gate for "+rid)
        if g["release_for_frozen_inference"]:
            require(g["fitted_nights_screened"]==6173,"incomplete fitted comparison")
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("inputs","roster","gate","model-root","frozen-reader","output"):
        p.add_argument("--"+name,required=True,type=Path)
    p.add_argument("--only",nargs="+",help="Prespecified subset; retain full archive roster as denominator")
    args=p.parse_args()
    mod=runtime(args.frozen_reader)
    roster={r["record_id"]:r for r in load(args.roster)["records"]}
    require(len(roster)==32,"fixed public 32-subject roster")
    gates=load_gate(args.gate,mod,roster)
    requested=set(args.only or roster)
    require(requested<=set(roster),"unknown requested subject")
    rows=[]; runs=[]; predict=None
    for rid in sorted(roster):
        row={"record_id":rid}
        rows.append(row)
        g=gates.get(rid)
        if rid not in requested or g is None or not g["release_for_frozen_inference"]:
            row["status"]=("outside_this_run" if rid not in requested else "unverified_overlap" if g is None else "overlap_not_released")
            continue
        file=args.inputs/(rid+".npz")
        meta_file=args.inputs/(rid+".json")
        if not meta_file.is_file() or not file.is_file():
            row["status"]="paired_input_pending"
            continue
        meta=load(meta_file)
        require(meta["record_id"]==rid and meta["source_signal_sha256"]==roster[rid]["signal_sha256"] and
            meta["input_npz_sha256"]==g["input_npz_sha256"]==sha(file),"wrong paired input "+rid)
        require(meta["status"]=="pair_verified" and all(meta[k] is True for k in
            ["companion_channels_equal","complete_pressure_targets_match_registered_plan",
             "complete_pressure_values_and_mask_match_registered_input"]),"unverified pressure replay "+rid)
        with np.load(file,allow_pickle=False) as data:
            pressure=data["x_pressure"]; thermal=data["thermal_flow"]; starts=data["geometric_starts"]
            y=data["targets"]; marked=data["source_marked_positive"]; masks={s:data[s+"_valid"] for s in SENSORS}
            require(pressure.dtype==thermal.dtype==np.float32 and pressure.ndim==2 and pressure.shape[0]==4 and
                thermal.shape==pressure.shape[1:] and len(thermal)%32==0,"paired signal shape "+rid)
            dur=pressure.shape[1]//32
            require(np.array_equal(starts,np.arange(900,dur-900-80+1,10)) and np.isin(y,[-1,0,1]).all()
                    and y.shape==starts.shape and all(b.dtype==bool and b.shape==starts.shape for b in masks.values()),"window plan "+rid)
            for s in SENSORS:
                seconds=data[s+"_valid_1s"]
                require(seconds.shape==(dur,) and seconds.dtype==bool,"one-second mask shape "+rid)
                bad=np.r_[0,np.cumsum(~seconds)]
                require(np.array_equal(bad[starts+80]==bad[starts],masks[s]),"complete context quality "+rid)
            common=masks["pressure"]&masks["thermal"]
            known=y>=0
            require(marked.shape==y.shape and np.isin(marked,[0,1]).all() and
                    np.array_equal(marked[known],y[known]),"marked native centers "+rid)
            row["geometric_windows"]=len(starts)
            row["known_centers_before_quality"]=int(known.sum())
            row["known_positive_centers_before_quality"]=int((y==1).sum())
            row["source_marked_positive_centers_before_quality"]=int(marked.sum())
            row["source_signal_sha256"]=g["source_signal_sha256"]
            row["pair_npz_sha256"]=meta["input_npz_sha256"]
            row["varying_flow_in_common_known_windows"]=meta["varying_flow_in_common_known_windows"]
            row["paired_input_audit_sha256"]=sha(meta_file)
            for name in [*SENSORS,"both"]:
                valid=common if name=="both" else masks[name]
                row[name+"_valid_windows"]=int(valid.sum())
                row[name+"_known_windows"]=int((valid&known).sum())
                row[name+"_known_positive_windows"]=int((valid&(y==1)).sum())
                row[name+"_source_marked_positive_windows"]=int((valid&marked.astype(bool)).sum())
            row["strict_coverage"]={s:float(b.mean()) for s,b in masks.items()}
            use=common&known
            if not use.any():
                row["status"]="no_common_supervised_windows"
                continue
            target=y[use]
            if predict is None: predict=mod.init_frozen(args.model_root)
            probs=predict_pair(predict,pressure,thermal,starts[use])
        row["status"]="scored"
        row["paired_starts_sha256"]=array_sha(starts[use],"<i8")
        row["paired_targets_sha256"]=array_sha(target,"i1")
        row["metrics"]={s:stats(mod,target,probs[s]) for s in SENSORS}
        row["delta_pressure_minus_thermal"]=delta(row["metrics"]["pressure"],row["metrics"]["thermal"])
        row["probability_sha256"]={s:array_sha(probs[s],"<f4") for s in SENSORS}
        pp=probs["pressure"]>=mod.THRESHOLD; tt=probs["thermal"]>=mod.THRESHOLD
        row["discordant_positive_reference"]={"only_pressure_detected":int(np.sum((target==1)&pp&~tt)),
                                               "only_thermal_detected":int(np.sum((target==1)&~pp&tt))}
        runs.append((target,probs))
        print(rid,len(target),flush=True)
    coverage_keys=("geometric_windows","known_centers_before_quality","known_positive_centers_before_quality",
        "pressure_valid_windows","thermal_valid_windows","both_valid_windows","pressure_known_windows","thermal_known_windows",
        "both_known_windows","pressure_known_positive_windows","thermal_known_positive_windows","both_known_positive_windows",
        "source_marked_positive_centers_before_quality","pressure_source_marked_positive_windows","thermal_source_marked_positive_windows","both_source_marked_positive_windows")
    coverage={k:sum(r.get(k,0) for r in rows) for k in coverage_keys}
    summary={}
    if runs:
        all_y=np.concatenate([y for y,_ in runs])
        summary={s:stats(mod,all_y,np.concatenate([probs[s] for _,probs in runs])) for s in SENSORS}
        summary["pressure_minus_thermal"]=delta(summary["pressure"],summary["thermal"])
        summary["paired_participant_bootstrap_95_percentile"]=paired_intervals(mod,runs,5000,27742)
    out={"schema":"apsaa_frozen_paired_night_v1","status":"finished","acquisition":"APSAA Embletta Gold paired 50 Hz nasal pressure / 10 Hz oronasal thermal, same source night and annotations",
        "reference":"Pressure-informed manual scoring; compares real sensor-plus-bandwidth acquisitions against the same source clock and scorer.",
        "evaluation":"On the same four-channel quality-valid contexts with common known central apnea/hypopnea target. Unknown references and no-output intervals kept in exposure accounting; no manual sleep/AHI outcome.",
        "bootstrap":"5000 paired cluster resamples of the scored subject keys, with replacement, seed 27742. Metrics are pooled-window estimates, undefined draws excluded; differences are pressure minus thermal.",
        "frozen_checkpoint_sha256":mod.CHECKPOINT,"frozen_threshold":mod.THRESHOLD,"training_manifest_sha256":mod.TRAIN_MANIFEST,
        "frozen_runtime_sha256":sha(args.frozen_reader),"code_sha256":sha(Path(__file__)),"roster_sha256":sha(args.roster),
        "training_overlap_gate_sha256":sha(args.gate),"source_roster":len(roster),"eligible_gate_nights":sum(g["release_for_frozen_inference"] for g in gates.values()),
        "scored_nights":len(runs),"coverage":coverage,"common_window_metrics":summary,"records":rows}
    args.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf8")


if __name__=="__main__":
    main()

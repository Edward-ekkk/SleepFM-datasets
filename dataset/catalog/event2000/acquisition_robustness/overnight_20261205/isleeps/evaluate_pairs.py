"""Frozen same-night nasal-pressure versus thermal evaluation on the fixed five iSLEEPS nights."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

from build_pairs import array_sha, ensure, load, sha, write


def local_frozen_prediction(mod, model_root, receipt):
    """The original fitting manifest stays on its host; local inference uses the released parameters and code."""
    import torch
    cp=model_root/"models/respiratory/checkpoints"
    bindings={"CONFIG.json":mod.MODEL_CONFIG,"SOURCE_RELEASE.json":mod.SOURCE_RELEASE,
              "evaluation/IDENTITY.json":mod.EVALUATION_IDENTITY,
              "models/respiratory/checkpoints/best_model.pt":mod.CHECKPOINT,
              "models/respiratory/checkpoints/DECODER.json":mod.DECODER}
    ensure(all(sha(model_root/name)==digest for name,digest in bindings.items()),"local released files")
    ensure(receipt["training_manifest_sha256"]==mod.TRAIN_MANIFEST and receipt["checkpoint_sha256"]==mod.CHECKPOINT,
           "in-place training manifest receipt")
    release=load(model_root/"SOURCE_RELEASE.json")
    code=model_root/"code"
    for name,expected in release["files"].items():
        if name.startswith("timebase_window_current_v1/") and name.endswith(".py"):
            ensure(sha(code/name)==expected,"released source "+name)
    ensure(load(cp/"DECODER.json")["threshold"]==mod.THRESHOLD,"released threshold")
    sys.path.insert(0,str(code))
    from timebase_window_current_v1.train import build,autocast
    from timebase_window_current_v1.runtime import set_seed
    set_seed(42,2)
    device=torch.device("cuda:0")
    ensure(torch.cuda.get_device_name(device)==receipt["local_toolchain"]["device"] and
           torch.__version__==receipt["local_toolchain"]["torch"],"local runtime description")
    network=build(load(model_root/"CONFIG.json"),device)
    network.load_state_dict(torch.load(cp/"best_model.pt",map_location="cpu",weights_only=False)["model"],strict=True)
    network.eval()
    ensure(sum(v.numel() for v in network.parameters())==84082,"released architecture")
    def predict(x):
        with torch.inference_mode(),autocast(device):
            logits=network(torch.from_numpy(np.ascontiguousarray(x)).to(device))["main_logits"].float()
            return logits.softmax(-1)[:,1].cpu().numpy()
    return predict


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ["inputs","protocol","prior","pair-runtime","frozen-runtime","model-root","output"]:
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--local-model-receipt",type=Path)
    args=parser.parse_args()
    p=load(args.protocol)
    summary=load(args.inputs/"inputs_summary.json")
    prior=load(args.prior)
    ensure(sha(args.protocol)==summary["protocol_sha256"] and summary["roster_sha256"]==prior["manifest_sha256"]
        and summary["gate_sha256"]==prior["dedup_receipt_sha256"] and prior["evaluation_code_sha256"]==sha(args.frozen_runtime),
        "frozen source and patient receipt identities")
    ensure(sha(args.pair_runtime)=="f5e880a57143448549a89d38557ec8306b9afdc9c7cad3dfddfa683aa164af13","paired runtime")
    spec=importlib.util.spec_from_file_location("pair_runtime",args.pair_runtime)
    pair=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pair)
    mod=pair.runtime(args.frozen_runtime)
    ensure(mod.THRESHOLD==p["threshold"]==prior["threshold"] and mod.CHECKPOINT==p["checkpoint_sha256"]==prior["frozen_checkpoint_sha256"],"frozen model/cutoff")
    local_receipt=load(args.local_model_receipt) if args.local_model_receipt else None
    predict=local_frozen_prediction(mod,args.model_root,local_receipt) if local_receipt else mod.init_frozen(args.model_root)
    baseline={r["record_key"]:r for r in prior["records"]}
    pooled=[]; rows=[]
    for receipt in summary["records"]:
        rid=receipt["record_id"]; historic=baseline["isleeps_combined:"+rid]
        path=args.inputs/(rid+".npz")
        ensure(sha(path)==receipt["input_npz_sha256"] and receipt==load(args.inputs/(rid+".json")) and
            receipt["old_source_plan_exact"] and receipt["original_normalized_thermal_and_companions_exact"] and
            receipt["common_normalized_companions_exact"] and historic["status"]=="scored","input provenance "+rid)
        with np.load(path,allow_pickle=False) as z:
            old=z["x_thermal"]; pressure=z["pressure_flow"]; starts=z["starts"]; target=z["targets"]
            pm=z["pressure_valid"]; tm=z["thermal_valid"]
            for sensor,mask in [("pressure",pm),("thermal",tm)]:
                valid=z[sensor+"_valid_1s"]
                prefix=np.r_[0,np.cumsum(~valid,dtype=int)]
                ensure(np.array_equal(mask,prefix[starts+80]==prefix[starts]),"window quality")
            keep=pm&tm&(target>=0)
            ensure(np.array_equal(keep,tm&(target>=0)) and np.array_equal(keep,pm&(target>=0)),
                   "all rated common windows must coincide with the original thermal decision batches")
            yy=target[keep]; ss=starts[keep]
            ensure(array_sha(yy,"i1")==receipt["common_targets_sha256"] and array_sha(ss,"<i8")==receipt["common_known_starts_sha256"]
                   and np.array_equal(yy,z["source_marked"][keep]),"common source reference")
            x=old.copy(); x[0]=pressure
            predicted=pair.predict_pair(predict,x,old[0],ss)
        scores={s:pair.stats(mod,yy,predicted[s]) for s in pair.SENSORS}
        hashes={s:array_sha(predicted[s],"<f4") for s in pair.SENSORS}
        parity=hashes["thermal"]==historic["prediction_probability_float32_sha256"]
        if not local_receipt:
            ensure(parity,"previous full frozen thermal probability mismatch "+rid)
        historical_cm={k:historic["window_metrics"][k] for k in ["tn","fp","fn","tp"]}
        current_cm={k:scores["thermal"][k] for k in historical_cm}
        delta_cm={k:current_cm[k]-historical_cm[k] for k in historical_cm}
        th=predicted["thermal"]>=p["threshold"]
        pr=predicted["pressure"]>=p["threshold"]
        rows.append(dict(record_id=rid,counts=receipt["counts"],geometry=receipt["geometry"],shared_targets_sha256=receipt["common_targets_sha256"],
            shared_starts_sha256=receipt["common_known_starts_sha256"],source_signal_sha256=receipt["signal_sha256"],
            old_thermal_probabilities_reproduced_exactly=parity,historic_thermal_confusion=historical_cm,
            current_minus_historic_thermal_confusion=delta_cm,historic_thermal_average_precision=historic["window_metrics"]["average_precision"],
            probability_sha256=hashes,metrics=scores,
            pressure_minus_thermal=pair.delta(scores["pressure"],scores["thermal"]),
            positive_switches={"thermal_negative_pressure_positive":int(np.sum((yy==1)&~th&pr)),
                               "thermal_positive_pressure_negative":int(np.sum((yy==1)&th&~pr))},
            negative_switches={"thermal_negative_pressure_positive":int(np.sum((yy==0)&~th&pr)),
                               "thermal_positive_pressure_negative":int(np.sum((yy==0)&th&~pr))}))
        pooled.append((yy,predicted))
        print(rid, scores["pressure"]["sensitivity"],scores["thermal"]["sensitivity"],flush=True)

    yy=np.concatenate([a for a,_ in pooled])
    metrics={s:pair.stats(mod,yy,np.concatenate([v[s] for _,v in pooled])) for s in pair.SENSORS}
    ensure([r["record_id"] for r in rows]==p["record_ids"],"all five fixed roster records")
    result=dict(status="complete",dataset="iSLEEPS",center="National Institute of Mental Health and Neuro Sciences, Bengaluru, India",
        acquisition="Previously registered and deduplicated ischemic stroke nights. Paired input extension; new original recordings: 0.",
        reference="Native, human-assigned respiratory event list; known-sleep and uncertainty masks follow the registered source reader. Single shared reference for both real airflow signals. No sensor-isolated re-scoring in the released file.",
        protocol_sha256=sha(args.protocol),model_checkpoint_sha256=p["checkpoint_sha256"],threshold=p["threshold"],seed=42,
        training_manifest_verification=local_receipt if local_receipt else "verified in place in the frozen runtime",
        evaluation_code_sha256=sha(Path(__file__)),frozen_runtime_sha256=sha(args.frozen_runtime),inputs_summary_sha256=sha(args.inputs/"inputs_summary.json"),
        prior_frozen_run_sha256=sha(args.prior),paired_runtime_sha256=sha(args.pair_runtime),record_gate_sha256=summary["gate_sha256"],
        mesa_mros_gate_sha256=summary["mesa_mros_gate_sha256"],source_events_sha256=summary["source_events_sha256"],
        roster=rows,record_count=len(rows),shared_supervised_windows=int(len(yy)),shared_positive_windows=int(yy.sum()),
        shared_negative_windows=int((yy==0).sum()),cohort_counts={v:{k:sum(r["counts"][v][k] for r in rows)
        for k in rows[0]["counts"][v]} for v in rows[0]["counts"]},metrics_on_pooled_common_windows=metrics,
        pooled_delta_pressure_minus_thermal=pair.delta(metrics["pressure"],metrics["thermal"]),
        interpretation="Descriptive pooled windows from five fixed intermediate-coverage stroke nights, with per-night results. No population-level CI or person-level disjointness guarantee. Differing sensor acquisition and native bandwidth are not isolated. No thresholds tuned.")
    write(args.output,result)


if __name__=="__main__":
    main()

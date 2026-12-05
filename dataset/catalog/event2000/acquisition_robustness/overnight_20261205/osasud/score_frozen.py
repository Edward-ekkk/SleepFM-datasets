"""Score only overlap-released native four-lead OSASUD windows with the archived model."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys
import numpy as np

here=Path(__file__).resolve().parent;top=here.parent;old=top.parent/"acquisition_robustness_20261205/round276";data=top.parent/"dataset_acquisition_20261129/SleepFM/dataset"
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for buf in iter(lambda:f.read(2**20),b""):h.update(buf)
    return h.hexdigest()
def arr(a,dt):return hashlib.sha256(np.asarray(a,dtype=dt).tobytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(f,v):tmp=f.with_suffix(".tmp");tmp.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n",encoding="utf8",newline="\n");tmp.replace(f)
def module(p):
    s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def rates(tp,observable,allpositive):
    return dict(known_positive_observability=observable/allpositive if allpositive else None,recall_among_observable_positives=tp/observable if observable else None,
                effective_detection_of_all_known_positives=tp/allpositive if allpositive else None)
def main():
    arg=argparse.ArgumentParser();arg.add_argument("--gate",default=here/"public_gate.json",type=Path);a=arg.parse_args()
    src=read(here/"source_30.json");protocol=read(here/"fixed_protocol.json")
    assert sha(here/"source_30.json")=="1b82ee75347690471c68792e159a23d503e8f5013be694da4b7dfa6c3f44ec88"
    assert src["fixed_protocol_sha256"]==sha(here/"fixed_protocol.json")
    gate=read(a.gate);assert gate["inputs"]["manifest_sha256"]==protocol["train_manifest_sha256"]
    assert gate["inputs"]["roster_sha256"]==sha(here/"source_30.json")
    by={r["record_id"]:r for r in gate["records"]}
    oldrun=read(old/"inference_result.json");replay=read(old/"inference_public_replay.json");oldmanifest=read(old/"candidate_manifest.json")
    assert oldrun["manifest_sha256"]==sha(old/"candidate_manifest.json") and oldrun["frozen_checkpoint_sha256"]==replay["frozen_checkpoint_sha256"]==protocol["model_checkpoint_sha256"]
    assert oldrun["seed"]==replay["seed"]==42 and oldrun["threshold"]==replay["threshold"]==protocol["threshold"]
    oldrows={r["record_key"]:r for r in oldrun["records"] if r["dataset_id"]=="OSASUD"}
    replays={r["record_key"]:r for r in replay["records"] if r["dataset_id"]=="OSASUD"}
    assert set(replays)==set(oldrows)=={"OSASUD:patient_11","OSASUD:patient_22"}
    for key,r in oldrows.items():
        assert r["window_metrics"]==replays[key]["window_metrics"] and r["prediction_probability_float32_sha256"]==replays[key]["prediction_probability_float32_sha256"]
    checks={r["record_key"]:r for r in oldmanifest["records"] if r["dataset_id"]=="OSASUD"}
    sys.path.insert(0,str(data));from experiment_ready.remaining_v1.reader import RemainingWindowDataset
    sys.path.insert(0,str(top/"isleeps"));from evaluate_pairs import local_frozen_prediction
    mod=module(old/"evaluate_medium.py");net=None
    p=here/"scored";p.mkdir(exist_ok=True)
    source_regs=data/"experiment_ready/remaining_v1/registry.jsonl"
    assert sha(source_regs)==src["technical_registry_sha256"]
    regs={r["record_id"]:r for r in map(json.loads,source_regs.read_text().splitlines()) if r["dataset_id"]=="OSASUD"}
    result=[]
    for row in src["records"]:
        rid=row["record_id"];key=row["record_key"];g=by.get(rid,{})
        if g.get("release_for_frozen_inference") is not True:continue
        rr=regs[rid]
        assert g["source_signal_sha256"]==row["source_signal_sha256"]==rr["signal_sha256"] and g["plan_sha256"]==row["plan_sha256"]==rr["plan_sha256"]
        assert g["fitted_nights_screened"]==6173 and g["additional_visits_of_training_people_screened"]==122 and g["fitted_and_extra_unresolved_waveform_alerts"]==0
        assert g.get("formal_template_identity_sha256"),"FORMAL_TEMPLATE_NOT_BOUND"
        stamp=dict(source_signal_sha256=row["source_signal_sha256"],plan_sha256=row["plan_sha256"],starts_sha256=row["model_input_starts_sha256"],
                   target_sha256=row["model_targets_sha256"],model_sha256=protocol["model_checkpoint_sha256"],threshold=protocol["threshold"],scoring_script_sha256=sha(Path(__file__)),
                   formal_template_identity_sha256=g["formal_template_identity_sha256"],release_origin=g["evidence_origin"])
        file=p/(rid+".json")
        if file.exists():
            prev=read(file);assert prev["input_evidence"]==stamp;result.append(prev);continue
        reader=RemainingWindowDataset(source_regs,dataset_id="OSASUD",person_ids=[rr["person_group_id"]],mode="supervised",dataset_root=data,
                                      domain="adult_stroke_nasal_pressure_1s_labels",reference="expert_native_1s_bins")
        t=reader.targets[0];starts=reader.starts[0]
        assert arr(starts,"<i8")==stamp["starts_sha256"] and arr(t,"i1")==stamp["target_sha256"] and len(reader)==row["four_channel_predictable_windows"]
        if key in oldrows:
            prev=oldrows[key];bound=checks[key];assert bound["source_signal_sha256"]==stamp["source_signal_sha256"] and bound["source_plan_sha256"]==stamp["plan_sha256"]
            m=prev["window_metrics"];assert m["windows"]==len(t) and m["positive_windows"]==int(t.sum()) and prev["positive_annotation_retention"]["annotated_geometric_positive_centers"]==row["all_known_positive_centers"]
            counts={k:m[k] for k in ("tn","fp","fn","tp")};prob=prev["prediction_probability_float32_sha256"];origin="reused_verified_frozen_pilot"
        else:
            if net is None:net=local_frozen_prediction(mod,top/"isleeps/model_local",read(top/"isleeps/local_model_receipt.json"))
            preds=[]
            for begin in range(0,len(reader),64):
                sample=[reader[i] for i in range(begin,min(begin+64,len(reader)))]
                x=np.stack([s[0] for s in sample]);labels=np.asarray([s[1] for s in sample])
                assert x.shape[1:]==(4,2560) and np.isfinite(x).all() and np.array_equal(labels,t[begin:begin+len(sample)])
                preds.append(net(x))
            probs=np.concatenate(preds);assert len(probs)==len(t) and np.isfinite(probs).all()
            pred=probs>=protocol["threshold"];y=t.astype(bool)
            counts=dict(tn=int((~y&~pred).sum()),fp=int((~y&pred).sum()),fn=int((y&~pred).sum()),tp=int((y&pred).sum()))
            prob=arr(probs,"<f4");origin="frozen_local_source_reader"
        assert counts["tp"]+counts["fn"]==row["four_channel_predictable_positive_centers"] and sum(counts.values())==len(t)
        d=dict(**row,**counts,input_evidence=stamp,prediction_probability_float32_sha256=prob,score_origin=origin,
               **rates(counts["tp"],row["four_channel_predictable_positive_centers"],row["all_known_positive_centers"]))
        save(file,d);result.append(d)
    keys=["all_geometric_windows","known_center_windows","four_channel_predictable_windows","all_known_positive_centers","four_channel_predictable_positive_centers",
          "known_positives_lost_any_input","known_positives_lost_missing_oxygen_context","known_positives_lost_other_input_only","tn","fp","fn","tp"]
    totals={k:sum(r[k] for r in result) for k in keys}
    totals.update(rates(totals["tp"],totals["four_channel_predictable_positive_centers"],totals["all_known_positive_centers"]))
    obj=dict(status="COMPLETE" if len(result)==30 else "PARTIAL",registered_records=30,scored_records=len(result),previous_pilot_ids=["patient_11","patient_22"],new_original_records=0,
             aggregate_scored_records=totals,all30_source_before_gate={k:sum(r[k] for r in src["records"]) for k in keys[:-4]},
             source_30_sha256=sha(here/"source_30.json"),protocol_sha256=sha(here/"fixed_protocol.json"),gate_snapshot_sha256=sha(a.gate),
             frozen_checkpoint_sha256=protocol["model_checkpoint_sha256"],threshold=protocol["threshold"],prior_prediction_result_sha256=sha(old/"inference_result.json"),
             records=result,remaining_ids=[r["record_id"] for r in src["records"] if r["record_id"] not in {x["record_id"] for x in result}])
    save(here/"results.json",obj);print(obj["status"],len(result),totals)
if __name__=="__main__":main()

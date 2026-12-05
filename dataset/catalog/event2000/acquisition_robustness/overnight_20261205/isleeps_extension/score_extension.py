"""Score only source-verified and independently overlap-released extension nights using frozen parameters."""
import argparse
import importlib.util
from pathlib import Path
import sys
import subprocess
import tempfile

import numpy as np

from prepare_extension import SourceReader,arrsha,check,jsonread,save,sha


def read_gate(gate,source,roster_digest):
    check(gate["status"] in {"PARTIAL","COMPLETE"} and gate["fixed_roster_sha256"]==roster_digest,"gate/roster identity")
    rows={}
    for entry in gate["records"]:
        if not entry.get("release_for_frozen_inference"):
            continue
        rid=entry.get("record_id") or entry["record_key"].split(":")[-1]
        check(rid in source and entry["fitted_nights_screened"]==6173 and entry["related_unfitted_visits_checked"]==122 and
              entry["source_signal_sha256"]==source[rid].get("registered_thermal_signal_sha256") and
              source[rid]["MESA_MrOS_record_gate"]=="PASS","unbound overlap gate "+rid)
        check(rid not in rows,"duplicate source record in gate")
        rows[rid]=entry
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for argument in ["dataset","raw","roster","native","gate","analysis-protocol","pair-runtime","frozen-runtime","pilot-code","model-root","local-model-receipt","output"]:
        parser.add_argument("--"+argument,type=Path,required=True)
    parser.add_argument("--source-python",type=Path,help="Optional original EDF/SciPy interpreter, on the same machine as inference")
    args=parser.parse_args()
    sys.path.insert(0,str(args.pilot_code.resolve()))
    from evaluate_pairs import local_frozen_prediction
    check(sha(args.pair_runtime)=="f5e880a57143448549a89d38557ec8306b9afdc9c7cad3dfddfa683aa164af13","paired runtime identity")
    spec=importlib.util.spec_from_file_location("paired_runtime",args.pair_runtime)
    pair=importlib.util.module_from_spec(spec); spec.loader.exec_module(pair)
    mod=pair.runtime(args.frozen_runtime)
    fixed=jsonread(args.roster); gate=jsonread(args.gate); native=jsonread(args.native)
    settings=jsonread(args.analysis_protocol); roster_digest=sha(args.roster)
    check(native["fixed_roster_sha256"]==settings["fixed95_sha256"]==roster_digest and fixed["threshold"]==mod.THRESHOLD and
          fixed["model_checkpoint_sha256"]==mod.CHECKPOINT and sha(Path(__file__).with_name("prepare_extension.py"))==native["reader_sha256"],"frozen analysis inputs")
    observed={r["record_id"]:r for r in native["records"]}; manifest={r["record_id"]:r for r in fixed["records"]}
    released=read_gate(gate,observed,roster_digest)
    check(all(observed[r]["status"]=="source_verified" for r in released),"native source release absent")
    args.output.mkdir(exist_ok=True,parents=True); (args.output/"private_predictions").mkdir(exist_ok=True)
    predictor=None; source=None
    for rid in manifest:
        if rid not in released:
            continue
        receipt=observed[rid]
        path=args.output/(rid+".json")
        scoresfile=args.output/"private_predictions"/(rid+".npz")
        if path.exists() and scoresfile.exists():
            prev=jsonread(path)
            check(prev["source_signal_sha256"]==released[rid]["source_signal_sha256"] and prev["scores_file_sha256"]==sha(scoresfile)
                  and prev["scoring_code_sha256"]==sha(Path(__file__)),"existing scored fold binding "+rid)
            continue
        if predictor is None:
            predictor=local_frozen_prediction(mod,args.model_root,jsonread(args.local_model_receipt))
            if not args.source_python:
                source=SourceReader(args.dataset,args.raw,args.roster)
        if args.source_python:
            with tempfile.TemporaryDirectory(prefix="paired_",dir=args.output/"private_predictions") as scratch:
                materialized=Path(scratch)/"one.npz"
                subprocess.run([str(args.source_python),str(Path(__file__).with_name("read_one.py")),
                    "--id",rid,"--dataset",str(args.dataset),"--raw",str(args.raw),"--roster",str(args.roster),
                    "--native",str(args.native),"--output",str(materialized)],check=True)
                with np.load(materialized,allow_pickle=False) as computed:
                    thermal,pressure,starts,target=(computed[k] for k in ["thermal","pressure","starts","targets"])
        else:
            rebuilt,arrays=source.prepare_row(manifest[rid],with_arrays=True)
            check(rebuilt==receipt and arrays is not None,"independent EDF/XLSX replay "+rid)
            thermal,pressure,starts,target=arrays
        check(target.size>0 and starts.shape==target.shape and arrsha(target,"i1")==receipt["common_targets_sha256"],"target integrity")
        x=thermal.copy(); x[0]=pressure
        predictions=pair.predict_pair(predictor,x,thermal[0],starts)
        stats={s:pair.stats(mod,target,predictions[s]) for s in pair.SENSORS}
        pr=predictions["pressure"]>=mod.THRESHOLD; th=predictions["thermal"]>=mod.THRESHOLD
        np.savez_compressed(scoresfile,targets=target,pressure=predictions["pressure"],thermal=predictions["thermal"])
        save(path,dict(record_id=rid,status="scored",cohort="nonpilot_fixed95",fixed_roster_sha256=roster_digest,
             gate_receipt_sha256_at_scoring=sha(args.gate),record_release={k:released[rid][k] for k in
                 ["fitted_nights_screened","related_unfitted_visits_checked","source_signal_sha256","release_for_frozen_inference"]},
             source_signal_sha256=receipt["registered_thermal_signal_sha256"],source_plan_sha256=receipt["registered_thermal_plan_sha256"],
             common_targets_sha256=receipt["common_targets_sha256"],common_starts_sha256=receipt["common_starts_sha256"],
             thermal_window_coverage=receipt["thermal_window_coverage"],counts=receipt["counts"],model_sha256=mod.CHECKPOINT,threshold=mod.THRESHOLD,
             scoring_code_sha256=sha(Path(__file__)),analysis_protocol_sha256=sha(args.analysis_protocol),
             scores_file_sha256=sha(scoresfile),probability_sha256={s:arrsha(predictions[s],"<f4") for s in pair.SENSORS},
             metrics=stats,pressure_minus_thermal=pair.delta(stats["pressure"],stats["thermal"]),
             switches={str(int(label)):{"pressure_only":int(np.sum((target==label)&pr&~th)),
                       "thermal_only":int(np.sum((target==label)&~pr&th))} for label in [0,1]}))
        print(rid,len(target),int(target.sum()),flush=True)
    print("record-level releases reviewed",len(released),flush=True)


if __name__=="__main__":
    main()

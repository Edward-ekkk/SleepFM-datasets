"""Bind Dublin source tensors to both archived training-overlap runs and verify their leaf receipts."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

MAIN_PLAN="8fca4271dab0aee79b999d78723196a23f75075f8bc3504c57a6f2f056174361"
EXTRA_PLAN="2bee064a8af444c52698a05bd914ce1d0b4a3e1d948d10f61d55bb8ccb894d3a"
RUNS=(("shhs_training_v2_20261203_round247","plan.json",MAIN_PLAN,"3a1c305cffa2ddb918f036c9b91778f1e84cdbde133342b25ec11e123340b49d"),
      ("shhs_additional541_inventory_20261204_round253","plan.candidate.private.json",EXTRA_PLAN,"089a4c617e6b1653f8ef8ceb1627ea6fe5b89e9fd467d52424e5d35aebb2b61d"))

def read(p):
    return json.loads(p.read_bytes())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def dig(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def arrayhash(x,t):
    return hashlib.sha256(np.asarray(x,dtype=t).tobytes()).hexdigest()

def run(a):
    roster=read(a.roster);local={r["record_key"]:r for r in roster["records"]}
    protocol=read(a.protocol)
    assert sha(a.manifest)==protocol["training_manifest_sha256"] and len(local)==25 and sha(a.protocol)==roster["protocol_sha256"]
    train={r["cohort"]+":"+r["record_id"].removeprefix(r["cohort"]+"-"):r for r in read(a.manifest)["rows"]
           if r["status"]=="READY" and r["usage_role"]=="train" and not r["reserved_patient"] and not r["fitting_prohibited"]}
    people={r["canonical_person_id"].split(":")[-1] for r in train.values()}
    store=a.archive/"private_dedup"
    primary=store/RUNS[0][0]
    assert sha(primary/"plan.json")==MAIN_PLAN
    plan=read(primary/"plan.json")
    linked={r["record_key"] for r in plan["baselines"] if r["record_key"].split(":")[-1] in people}
    extra={r["record_key"] for r in plan["raw_inventory"] if r["record_key"].split(":")[-1] in people}-linked
    assert len(train)==6173 and len(people)==4316 and train.keys()<=linked and len(linked)==6177 and len(extra)==118
    old=store/"acquisition_robustness_20261205_round276"
    code=old/"screen_training_waveforms.py"
    assert sha(code)==read(old/"final_dedup_result.json")["inputs"]["screen_script_sha256"]
    spec=importlib.util.spec_from_file_location("phase_screen",code)
    base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
    wrapper=base.module(primary/"code/shhs_dedup_extension_d3a20a7ee32e9600.py",base.WRAP_SHA)
    algo=base.module(a.archive/"reference_code/dataset/experiment_ready/remaining_v1/dedup_algorithm.py",base.ALGO_SHA)
    alarms=Counter();details=[];bound={}
    for run_no,(dir_name,plan_name,plan_sha,run_id) in enumerate(RUNS):
        folder=store/dir_name;rd=folder/"runs"/run_id
        assert sha(folder/plan_name)==plan_sha
        plan=read(folder/plan_name);identity=read(rd/"run_identity.json")
        assert identity["plan_sha256"]==plan_sha and identity["coarse_phase_seconds"]==list(range(10))
        targets=sorted(plan["targets"],key=lambda q:q["record_key"])
        selected={i:q for i,q in enumerate(targets) if q["record_key"] in local}
        assert len(selected)==len(local)
        for batch in sorted({i//64 for i in selected}):
            contents=[];nt=0
            for i in range(batch*64,min((batch+1)*64,len(targets))):
                q=targets[i];key=q["record_key"];f=rd/"targets"/f"{i:06}.json";r=read(f)
                assert r["identity"]==dict(run_id=run_id,row_sha256=dig(q),record_key=key,kind="targets")
                assert r["status"]=="TARGET_VERIFIED" and r["ordinal"]==i and not r["labels_read"]
                nt+=len(r["queries"]);contents.append(dict(ordinal=i,sha256=sha(f)))
                if i not in selected:
                    continue
                s=local[key];file=Path(q["path"])
                assert sha(file)==q["sha256"]==r["native_cache_sha256"] and q["current_source_signal_sha256"]==s["source_signal_sha256"]
                assert q["clock_offset_seconds"]==0 and q["fs"]==32 and q["channel_order"]==["Flow","SpO2","Thor","Abdo"]
                with np.load(file,allow_pickle=False) as z:
                    x=z["x"];mask=z["signal_valid_1s"]
                assert list(x.shape)==s["expected_shape"] and [arrayhash(v,"<f4") for v in x]==s["comparison_lead_digests"]
                assert list(mask.shape)==s["comparison_mask_shape"] and arrayhash(mask,bool)==s["comparison_mask_sha256"]
                algo.FFT_CACHE.clear()
                templates,coarse,native=wrapper.select_templates(algo,x)
                template_file=Path(r["templates_path"])
                assert sha(template_file)==r["templates_sha256"] and templates==r["queries"]
                with np.load(template_file,allow_pickle=False) as z:
                    assert np.array_equal(np.stack(coarse),z["coarse"],equal_nan=True) and np.array_equal(np.stack(native),z["signal32"],equal_nan=True)
                assert len({v["start_seconds"] for v in templates})>=2
                marker=dict(cache_sha256=sha(file),source_signal_sha256=s["source_signal_sha256"],plan_sha256=s["plan_sha256"],
                            native_templates_sha256=arrayhash(native,"<f4"),distinct_starts=len({v["start_seconds"] for v in templates}))
                if run_no:
                    assert marker==bound[key]
                else:
                    bound[key]=marker
            batch_sha=dig(dict(run_id=run_id,batch=batch,receipts=contents))
            control=read(rd/"controls"/f"{batch:04}.json")
            assert control["identity"]==dict(run_id=run_id,batch_sha256=batch_sha,control_version="native_full_lags_verified_memory_phase10_v3")
            assert control["status"]=="PASS" and any(c["shift_seconds"]%10 and c["distinct_recovered_starts"]>=2 for c in control["positive_controls"])
            def leaf(pair):
                j,r=pair
                if run_no:
                    if not set(r["record_aliases"])&extra:
                        return None
                elif r["record_key"] not in linked:
                    return None
                elif r["record_key"] in train:
                    sig=train[r["record_key"]]["source_hdf_signature"]
                    assert [r[k] for k in ("source_path","source_size","source_mtime_ns")]==[sig[k] for k in ("path","size","mtime_ns")]
                cache=rd/"baseline_cache"/f"{j:06}.json";br=read(cache)
                assert br["identity"]==dict(run_id=run_id,row_sha256=dig(r),record_key=r["record_key"],kind="baseline_cache")
                assert br["status"]=="BASELINE_CACHE_VERIFIED" and br["ordinal"]==j
                f=rd/"screen_results"/f"batch_{batch:04}"/f"{j:06}.json"
                raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest();d=json.loads(raw)
                ident=dict(run_id=run_id,batch_sha256=batch_sha,baseline_row_sha256=dig(r),baseline_cache_receipt_sha256=sha(cache),query_records=len(contents),query_templates=nt)
                assert read(f.with_suffix(".sha256.json"))==dict(identity=ident,result_sha256=h)
                assert d["identity"]==ident and d["status"]=="SCREEN_COMPLETE" and d["baseline_ordinal"]==j and not d["labels_read"]
                assert d["coarse_peaks"]==d["native_peaks_evaluated"] and d["all_peak_cap"] is None and d["native_lag_cap"] is None and d["unverifiable_peaks"]==0
                return j,h,[targets[c["query_ordinal"]]["record_key"] for c in d["candidates"] if c["query_ordinal"] in selected]
            with ThreadPoolExecutor(8) as pool:
                leaves=[row for row in pool.map(leaf,enumerate(sorted(plan["baselines"],key=lambda r:r["record_key"]))) if row]
            assert len(leaves)==(161 if run_no else 6177)
            for _,_,hits in leaves:
                alarms.update(hits)
            details.append(dict(scope="linked_extra_views" if run_no else "fitted_and_four_extra",batch=batch,batch_sha256=batch_sha,
                                checked_leaves=len(leaves),receipt_digest=dig([(j,h) for j,h,_ in leaves]),batch_positive_control="PASS"))
    out=dict(roster_sha256=sha(a.roster),model_manifest_sha256=sha(a.manifest),fitted_nights=6173,fitted_people=4316,additional_visits=122,
             mesa_mros_report_sha256=roster["mesa_mros_sha256"],records=[dict(record_key=k,**bound[k],unresolved=alarms[k],released=not alarms[k]) for k in sorted(bound)],receipts=details)
    a.output.write_bytes((json.dumps(out,indent=2)+"\n").encode())
    print("Complete:",len(bound),"records;",sum(bool(n) for n in alarms.values()),"held")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("archive","manifest","roster","protocol","output"):
        p.add_argument("--"+opt,type=Path,required=True)
    run(p.parse_args())

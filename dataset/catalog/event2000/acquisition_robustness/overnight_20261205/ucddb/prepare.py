"""Bind all original Dublin signals and reconstruct center labels before and after input QC."""
import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyedflib


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def arr(a, dtype):
    return hashlib.sha256(np.asarray(a,dtype=dtype).tobytes()).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def save(path, data):
    path.write_bytes((json.dumps(data,indent=2,allow_nan=False)+"\n").encode())


def rows(p):
    return list(map(json.loads,p.read_bytes().splitlines()))


def prepare(a):
    root=a.dataset.resolve()
    sys.path.insert(0,str(root))
    from experiment_ready.common import strict_starts, exact_binary_targets
    from experiment_ready.prepare import source_rasters
    reg=root/"experiment_ready/registry.jsonl"
    registered=[r for r in rows(reg) if r["dataset_id"]=="UCDDB"]
    audits={r["record_id"]:r for r in rows(root/registered[0]["source_audit_registry"]) if r["dataset_id"]=="UCDDB"}
    original={r["record_id"]:r for r in rows(root/"catalog/records_UCDDB.jsonl")}
    events=defaultdict(list)
    for e in rows(root/registered[0]["event_catalog"]):
        if e["dataset_id"]=="UCDDB":
            events[e["record_id"]].append(e)
    xp=root/"experiment_ready/evidence/mesa_mros_duplicate_screen.json"
    compared={r["record_id"]:r for r in load(xp)["per_new_record"] if r["dataset_id"]=="UCDDB"}
    assert len(registered)==25 and set(original)==set(audits)==set(compared)=={r["record_id"] for r in registered}
    pins=registered[0]["source_catalog_pins"]
    assert all(sha(root/p)==s for p,s in pins.items())
    a.private.mkdir(parents=True,exist_ok=True)
    out=[]
    for r in registered:
        rid=r["record_id"];o=original[rid];sa=audits[rid];pr=compared[rid]
        raw=root/o["signal_path"];label=raw.with_name(rid+"_respevt.txt")
        signal=root/r["signal_npz_path"];plan=root/r["plan_path"]
        assert sha(raw)==o["signal_sha256"]==pr["source_sha256"]==sa["source_signal_sha256"] and o["file_sha256_matches_official"]
        label_digest=sha(label)
        assert label_digest==sa["source_label_sha256"]["events"]==sa["event_clock"]["source_label_sha256"]
        assert all(e["source_label_sha256"]==label_digest for e in events[rid])
        assert pr["admission"]=="PASS" and pr["existing_registered_records_signal_checked"]==5542 and not pr["unresolved_candidate"] and not pr["verified_existing_overlap"]
        assert sha(signal)==r["signal_npz_sha256"] and sha(plan)==r["plan_sha256"] and r["source_catalog_pins"]==pins
        assert r["event_training_ready"] and sa["event_clock"]["status"]=="ready"
        with pyedflib.EdfReader(str(raw)) as edf:
            assert len(edf.getSignalLabels())==o["channel_count"]
            for name, labelname in zip(("Flow","SpO2","Thor","Abdo"),("Flow","SpO2","ribcage","abdo")):
                src=sa["selected_channels"][name];index=src["index"]
                assert edf.getLabel(index).strip()==labelname and edf.getSampleFrequency(index)==8
                assert arr(edf.readSignal(index,digital=True),"<i4")==src["digital_sha256_int32"]
            oxygen=edf.readSignal(sa["selected_channels"]["SpO2"]["index"])
        with np.load(signal,allow_pickle=False) as z:
            x=z["x"];valid=z["signal_valid_1s"];n=len(valid)
            assert x.shape==(4,n*32) and np.array_equal(z["source_sampling_hz"],[8]*4)
        actual,_=strict_starts(valid,x)
        g=np.arange(900,n-900-80+1,10,dtype="int64")
        positive,uncertain,_,_=source_rasters(r,events[rid],n*32)
        centers=(g+40)*32
        unknown=np.r_[0,np.cumsum(uncertain,dtype=np.int64)]
        known=unknown[centers+320]==unknown[centers]
        y=exact_binary_targets(positive,g)
        y[~known]=-1
        eligible=np.isin(g,actual)
        with np.load(plan,allow_pickle=False) as pl:
            assert np.array_equal(g[eligible],pl["input_starts_seconds"])
            assert np.array_equal(y[eligible],pl["respiratory_target"])
        assert np.sum(known&eligible)==r["supervised_windows"]
        apnea=[e for e in events[rid] if e["apnea_hypopnea_positive"] and e["event_name"].startswith("APNEA-")]
        hyp=[e for e in events[rid] if e["apnea_hypopnea_positive"] and e["event_name"].startswith("HYP-")]
        assert len(apnea)+len(hyp)==sa["native_event_positive_count"]
        marks=[exact_binary_targets(source_rasters(r,es,n*32)[0],g).astype(bool) for es in (apnea,hyp)]
        ap,hy=marks
        family=np.zeros(len(g),np.int8)
        for level,mask in enumerate((ap&~hy,hy&~ap,ap&hy,(y==1)&~ap&~hy),1):
            family[(y==1)&mask]=level
        assert np.array_equal(family>0,y==1)
        bad=(~np.isfinite(oxygen)|(oxygen<=0)|(oxygen>100)).reshape(n,8).any(axis=1)
        q=np.r_[0,np.cumsum(bad)]
        oxygen_bad=q[g+80]>q[g]
        assert not (eligible&oxygen_bad).any()
        np.savez_compressed(a.private/(rid+".npz"),starts=g,labels=y,eligible=eligible,family=family,oxygen_bad=oxygen_bad)
        leads=[arr(x[i]*np.float32(100) if i==1 else x[i],"<f4") for i in range(4)]
        out.append(dict(record_id=rid,record_key=r["person_group_id"],raw_sha256=sha(raw),raw_labels_sha256=sha(label),
                        source_signal_sha256=sha(signal),plan_sha256=sha(plan),expected_shape=list(x.shape),
                        comparison_lead_digests=leads,comparison_mask_sha256=arr(valid,"bool"),comparison_mask_shape=list(valid.shape),
                        geometric_windows=len(g),unknown_centers=int((~known).sum()),known_centers=int(known.sum()),
                        known_positive=int((y==1).sum()),eligible_known=int((eligible&known).sum()),eligible_positive=int(((y==1)&eligible).sum()),
                        eligible_known_starts_sha256=arr(g[eligible&known],"<i8"),eligible_targets_sha256=arr(y[eligible&known],"i1"),
                        all_target_sha256=arr(y,"i1"),family_sha256=arr(family,"i1"),native_invalid_oxygen_seconds=int(bad.sum()),
                        known_positive_lost_bad_oxygen=int(((y==1)&~eligible&oxygen_bad).sum()),
                        known_positive_lost_other_input=int(((y==1)&~eligible&~oxygen_bad).sum())))
    save(a.output,dict(registry_sha256=sha(reg),protocol_sha256=sha(Path(__file__).with_name("protocol.json")),mesa_mros_sha256=sha(xp),records=out))
    print(len(out),"complete raw-signal and time/label bindings")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ("dataset","private","output"):
        parser.add_argument("--"+k,type=Path,required=True)
    prepare(parser.parse_args())

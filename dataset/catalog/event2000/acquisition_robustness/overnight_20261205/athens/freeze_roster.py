"""Freeze the current published pressure roster before computing any new thermal predictions."""
import argparse
import hashlib
import json
from pathlib import Path

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args(); rows=[]; inventory={}; excluded=[]
    for batch in sorted((a.dataset/"experiment_ready").glob("event2000_psgaudio_b[0-9][0-9][0-9]")):
        reg=batch/"registry.jsonl"; aud=batch/"native_source_validation.jsonl"
        source={r["record_id"]:r for r in map(json.loads,aud.read_bytes().splitlines())}
        records=list(map(json.loads,reg.read_bytes().splitlines()))
        inventory[batch.name]={"public_registry_sha256":sha(reg),"public_audit_sha256":sha(aud),"registry":len(records),"audit":len(source)}
        for r in records:
            rid=r["record_id"]; proof=source[rid]
            assert r["flow_modality"] in {"Pressure","Thermistor"} and r["dataset_id"]=="PSG_AUDIO"
            rows.append({"record_id":rid,"batch":batch.name,"person_group_id":r["person_group_id"],"registered_flow":r["flow_modality"],
                         "source_signal_sha256":r["signal_sha256"],"source_plan_sha256":r["plan_sha256"],
                         "native_cache_sha256":r["native_cache_sha256"],"native_adapter":proof["audit_script_sha256"],
                         "source_reference":r["references"][0]["reference"],"source_members_sha256":
                         hashlib.sha256(json.dumps(proof["source_files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()})
        excluded.extend({"record_id":rid,"batch":batch.name,"status":"AUDIT_ONLY_ABSENT_FROM_CURRENT_PUBLISHED_REGISTRY"} for rid in sorted(set(source)-{r["record_id"] for r in records}))
    assert len(rows)==len({r["record_id"] for r in rows})==270 and len(excluded)==5
    result={"cohort":"PSG-Audio Athens, V3 original RML and V3 EDF files","source_url":"https://doi.org/10.11922/sciencedb.00345",
            "roster_rule":"All canonical rows in eight public V3 batches, including four with registered thermal flow. No selection on labels, scores, coverage or clinical severity. Held and zero-common rows remain in the denominator. Archive aliases and previous two-night pilot constitute no new acquisition.",
            "comparison":"Pressure and thermistor on the same reference and unshifted windows, companions fixed to original pressure normalization. Separately assess usable exposure.",
            "source_inventory":inventory,"registry_nights":len(rows),"audit_only":excluded,"records":rows}
    data=(json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
    if a.output.exists() and a.output.read_bytes()!=data:
        raise ValueError("Existing frozen roster differs.")
    a.output.write_bytes(data); print("Frozen",len(rows),"nights;",len(excluded),"audit-only;",sha(a.output))
if __name__=="__main__":
    main()

"""Join stored candidate identities to the source registries; never read or export private reference waveforms."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROLES=["Flow","SpO2","Thor","Abdo"]
EXPECTED="64f63dbfc33f41831bbe1579c375c934a65b449e4e35bc45a7021d603affa917"


def run(snapshot,dataset):
    b=snapshot.read_bytes()
    assert sha256(b).hexdigest()==EXPECTED
    snap=json.loads(b)
    q=snap["queries"]
    keys=[json.loads(v) for v in (HERE.parent/"round058/records.jsonl").read_bytes().splitlines()]
    assert len(keys)==len(q)==1108
    plan=snapshot.with_name("public_dedup_phase10_plan_v2.candidate.private.json").read_bytes()
    digest=sha256(plan).hexdigest()
    assert digest=="df137ef979f265c1949cc2d344e3887e1635acc5d812c6cf2c868b52e41baf7f"
    plan=json.loads(plan)
    assert plan["targets"]==[item["row"] for item in q]
    by_hash={r["source_sha256"]:r for r in plan["baselines"]}
    assert len(by_hash)==len(plan["baselines"])==1630
    names=Counter(tuple(r["canonical_key"]) for r in by_hash.values())
    assert len(names)==1615 and Counter(names.values())=={1:1600,2:15}
    paired=json.loads((HERE/"athens_inputs.json").read_bytes())
    assert {k for k,n in names.items() if n==2}=={("PSG_AUDIO",k) for k in paired}
    assert len(set(t["canonical_key"] for t in plan["targets"]))==1108
    targets={t["canonical_key"]:t["sha256"] for t in plan["targets"]}
    for k,both in paired.items():
        assert targets["PSG_AUDIO:"+k]==both["Thermistor"]["native_cache_sha256"]
        for channel,z in both.items():
            rec=by_hash[z["native_cache_sha256"]]
            assert rec["canonical_key"]==["PSG_AUDIO",k]
            tag=rec["source_descriptor"].get("representation")
            assert (channel=="Thermistor")==(tag=="alternate_measured_thermal_same_original")
    selected=[dict(canonical_key=r["canonical_key"],expected_shape=r["expected_shape"],
                   source_sha256=r["source_sha256"],source_descriptor=dict(source_published_sha256=r["source_descriptor"]["source_published_sha256"]))
              for r in plan["baselines"] if r["canonical_key"][0] in ("PSG_IPA","respiration_insomnia")]
    assert len(selected)==102 and selected==json.loads((HERE/"references.json").read_bytes())
    remaining=Counter(v["canonical_key"][0] for v in by_hash.values())
    mapped=Counter()
    for target in plan["targets"]:
        source=by_hash[target["sha256"]]
        assert target["canonical_key"]==":".join(source["canonical_key"])
        assert target["record_id"]==source["canonical_key"][1]
        for k in ("channel_order","fs","expected_shape","clock_offset_seconds","array_format"):
            assert source[k]==target[k],k
        mapped[source["canonical_key"][0]]+=1
        remaining[source["canonical_key"][0]]-=1
    assert sum(remaining.values())==522 and min(remaining.values())>=0
    joined=[]
    files={}
    channels=Counter()
    maps=Counter()
    order=Counter()
    buffers=Counter()
    for i,(item,scope) in enumerate(zip(q,keys)):
        r=item["row"]
        t=item["receipt"]
        ex=r["existing_comparison_descriptor"]
        assert i==scope["query_ordinal"]==item["ordinal"]==t["ordinal"]
        assert r["record_key"]==scope["record_key"]
        assert r["dataset_id"]==scope["dataset_id"]
        assert t["status"]=="TARGET_VERIFIED"
        assert list(t["full_channel_sha256"])==ROLES==r["channel_order"]
        assert r["expected_shape"]==t["shape"] and r["fs"]==32
        assert all(re.fullmatch("[0-9a-f]{64}",s) for s in t["full_channel_sha256"].values())
        channels.update(t["full_channel_sha256"].values())
        buffers[t["native_cache_sha256"]]+=1
        maps[t["templates_sha256"]]+=1
        if i<128:
            continue
        assert ex["record_id"]==r["record_id"] and ex["dataset_id"]==r["dataset_id"]
        assert r["sha256"]==t["native_cache_sha256"]==ex["sha256"]
        assert ex["clock_offset_seconds"]==r["clock_offset_seconds"]==t["clock_offset_seconds"]==0
        assert t["labels_read"] is False
        assert len(t["queries"])==6 and t["distinct_starts"]==len({v["start_seconds"] for v in t["queries"]})
        assert sorted((x["kind"],x["region"]) for x in t["queries"])==[(a,b) for a in (0,1) for b in (0,1,2)]
        assert all(900<=v["start_seconds"] and v["start_seconds"]+1500<=r["expected_shape"][1]/32 for v in t["queries"])
        assert item["template_headers"]=={k:dict(shape=sz,dtype="float32",fortran_order=False) for k,sz in
                                          (("coarse.npy",[6,60]),("signal32.npy",[6,4,19200]))}
        f=r["current_source_registry"]
        if f not in files:
            body=(dataset/f).read_bytes()
            arr=[json.loads(x) for x in body.splitlines()]
            m={(x["dataset_id"],x["record_id"]):x for x in arr}
            assert len(m)==len(arr)
            files[f]=(sha256(body).hexdigest(),m)
        h,registry=files[f]
        assert r["current_source_registry_sha256"]==h
        entry=registry[r["dataset_id"],r["record_id"]]
        if r["array_format"]=="npz":
            assert r["current_source_signal_sha256"]==entry["signal_npz_sha256"]==ex["source_published_sha256"]
            assert entry["signal_shape"]==r["expected_shape"]==[4,32*entry["signal_duration_seconds"]]
            route="published_npz_to_comparison_view"
        else:
            assert r["array_format"]=="npy" and r["sha256"]==entry["native_cache_sha256"]
            assert r["current_source_signal_sha256"]==entry["signal_sha256"]
            assert entry["normalized_shape"]==r["expected_shape"]==[4,32*entry["duration_seconds"]]
            route="registry_native_array"
        coverage=scope["template_batch_by_scope"]
        assert coverage["mesa_mros"] is None
        assert coverage["shhs_extra"]==i//64
        assert coverage["shhs_main"]==(i//64 if i<896 else None)
        joined.append(dict(ordinal=i,record_key=scope["record_key"],dataset_id=r["dataset_id"],registry=f,
            link=route,seconds=r["expected_shape"][1]//32,probe_count=len(t["queries"]),
            distinct_start_times=t["distinct_starts"],template_comparison_receipts=coverage))
        order[t["distinct_starts"]]+=1
    assert len(joined)==980
    summary=dict(snapshot_sha256=EXPECTED,public_plan_sha256=digest,
        stored_public_reference_views=len(by_hash),distinct_source_record_keys=len(names),
        public_reference_keys_outside_candidate_keys=len(names)-len(targets),
        dual_airflow_keys=len(paired),candidates_also_in_reference_inventory=dict(mapped),
        reference_views_outside_candidate_hashes=dict(remaining),
        registry_sha256={f:v[0] for f,v in files.items()},
        ordered_keys_checked=len(q),all_channel_digests=len(q)*4,distinct_channel_digests=len(channels),
        duplicated_channel_hash_groups=sum(n>1 for n in channels.values()),
        distinct_array_digests=len(buffers),distinct_template_digests=len(maps),registry_rows_checked=len(joined),
        linked_by_dataset=Counter(i["dataset_id"] for i in joined),route=Counter(i["link"] for i in joined),
        distinct_start_counts=dict(order),total_probes=sum(r["probe_count"] for r in joined),
        missing_templates={k:sum(z["template_comparison_receipts"][k] is None for z in joined) for k in coverage},
        scope="This is a check of archived digests, shapes, offsets and joins only. Missing reference results are still missing.")
    return joined,summary


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    p.add_argument("dataset",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    joined,report=run(args.snapshot,args.dataset)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/"joined.jsonl").write_text("".join(json.dumps(v)+"\n" for v in joined),encoding="utf8")
    (args.output/"join.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(report["linked_by_dataset"],report["missing_templates"],report["distinct_channel_digests"])

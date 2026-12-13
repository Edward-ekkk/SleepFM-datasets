"""Bind the historical UCDDB/iSLEEPS screening to today's candidate signals.

The historical local files include controlled reference identifiers. Output is
limited to aggregate reference coverage and work on public candidate records.
"""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.parse import quote
import time

import numpy as np
import requests

CHANNELS = ["Flow", "SpO2", "Thor", "Abdo"]
REV = "71bee01e31b59573b885a6c459631e311fa6c9aa"


def checked(path, expected):
    b = path.read_bytes()
    assert sha256(b).hexdigest() == expected, path.name
    return b


def json_rows(b):
    return [json.loads(x) for x in b.splitlines() if x.strip()]


def read_public(name, expected):
    url = f"https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/{REV}/dataset/" + quote(name)
    for i in range(3):
        try:
            r = requests.get(url,timeout=(12,65))
            r.raise_for_status()
            assert sha256(r.content).hexdigest() == expected
            return r.content
        except (requests.RequestException, AssertionError):
            if i==2: raise
            time.sleep(2**i)


def coefficient(a,b):
    a=a.astype(np.float64); b=b.astype(np.float64)
    a-=a.mean(); b-=b.mean()
    scale=np.sqrt(np.sum(a*a)*np.sum(b*b))
    return float(np.sum(a*b)/scale) if scale>0 else None


def run(dataset, private_plan, previous):
    p = json.loads(checked(private_plan,"9286d59e6fb5d6574d61913a7f1931cb144b3a3953baccf5ef481e7d74e04853"))
    registry=json_rows(checked(dataset/"experiment_ready/training_ready_v2/registry.jsonl",p["registry_sha256"]))
    assert len(p["targets"])==len(registry)==1108
    ev = dataset/"experiment_ready/evidence"
    audit=json.loads(checked(ev/"mesa_mros_duplicate_screen.json","85a3797cba840b42da953ef1f3b5fd8b0010496ffdc9c90b39c2520d5fbb6c6f"))
    summary= audit["source_evidence"]
    previous_refs = json_rows(checked(previous/"full_signal_verified_final.local.jsonl",summary["existing_signal_results_local_only_sha256"]))
    frozen_refs={v["record_key"]:v for v in p["baselines"]}
    assert len(frozen_refs)==len(previous_refs)==len({(v["cohort"],v["record_id"]) for v in previous_refs})==5542
    for v in previous_refs:
        official=frozen_refs[v["cohort"]+":"+v["record_id"]]
        assert v["complete"] and v["shape"]==official["expected_shape"] and v["channel_sha256"]==official["previous_channel_sha256"]
        assert set(v["channel_sha256"])==set(CHANNELS) and not v["truncated_template_ids"]
    def identity(v):return (v["dataset_id"],v["record_id"])
    src_list=json.loads(checked(previous/"new_sources.local.json",summary["new_source_inventory_local_only_sha256"]))
    original={identity(v):v for v in src_list}
    source_rows={identity(v):v for v in json_rows(checked(ev/"source_records.jsonl","c63e5648f9442b3abae0dba1a0abf527c87e91130cfcaafc24492c9d437b9f9e"))}
    outcomes={identity(v):v for v in audit["per_new_record"]}
    assert len(original)==len(source_rows)==len(outcomes)==125
    for key,src in original.items():
        assert src["source_sha256"]==source_rows[key]["source_signal_sha256"]==outcomes[key]["source_sha256"]
    tmp=checked(previous/"new_templates.npz","e3b400e28d4b78cd7556f79d35ee7431bec254af262520b3e6dda9e6800f168b")
    with np.load(BytesIO(tmp),allow_pickle=False) as f:
        historical=f["signal32"]
    assert historical.shape==(741,4,600*32)
    del tmp
    candidates=[v for v in registry if identity(v) in original]
    assert len(candidates)==56
    sources={}
    for v in candidates:
        filename=v["source_registry"]
        if filename not in sources:
            sources[filename]={identity(e):e for e in json_rows(checked(dataset/filename,v["source_registry_sha256"]))}
    def one(q):
        key=identity(q); before=original[key]; admission=outcomes[key]
        assert admission["signal_screen_complete"] and admission["admission"]=="PASS" and not admission["unresolved_candidate"]
        assert not admission["verified_existing_overlap"] and admission["existing_registered_records_signal_checked"]==5542
        row=sources[q["source_registry"]][key]
        assert row["signal_npz_sha256"]==q["source_signal_sha256"]
        b=read_public(row["signal_npz_path"],q["source_signal_sha256"])
        with np.load(BytesIO(b),allow_pickle=False) as f:
            x=f["x"]; valid=np.asarray(f["signal_valid_1s"]).ravel().astype(bool)
        assert x.shape==(4,len(valid)*32) and x.shape[1]==before["signal32_trimmed_samples"]+57600
        seen={}
        for t in before["templates"]:
            second=t["start_seconds"]
            old=historical[t["template_id"]]
            if second in seen:
                assert np.array_equal(old,historical[seen[second]],equal_nan=True)
            else:
                seen[second]=t["template_id"]
        windows=[]
        for start,idx in sorted(seen.items()):
            h=historical[idx]; a=x[:,start*32:(start+600)*32]
            assert a.shape==h.shape==(4,19200)
            mask=np.repeat(valid[start:start+600],32)
            roles={}
            for c,name in enumerate(CHANNELS):
                m=mask & np.isfinite(a[c]) & np.isfinite(h[c])
                n=int(m.sum())
                roles[name]={"common_valid":n, "r":coefficient(a[c,m],h[c,m]) if n>=19008 else None}
            windows.append(dict(start_second=start,roles=roles))
        return dict(record_key=q["record_key"],dataset=q["dataset_id"],official_source_sha256=before["source_sha256"],current_signal_sha256=q["source_signal_sha256"],receipt=admission["admission"],selected_templates=len(before["templates"]),unique_windows=windows)
    with ThreadPoolExecutor(3) as pool:
        results=list(pool.map(one,candidates))
    return dict(reference_record_identifiers_released=False,reference_shapes_and_all_four_hashes_equal=5542,
                reference_cohort_counts=dict(Counter(r["cohort"] for r in previous_refs)),
                historical_candidate_screen_sha256=sha256((ev/"mesa_mros_duplicate_screen.json").read_bytes()).hexdigest(),
                original_sources_matching=125,quality_candidates_matching=56,records=results)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ["dataset","private_plan","previous_screen_directory","output"]:
        ap.add_argument(key,type=Path)
    args=ap.parse_args()
    result=run(args.dataset,args.private_plan,args.previous_screen_directory)
    args.output.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")

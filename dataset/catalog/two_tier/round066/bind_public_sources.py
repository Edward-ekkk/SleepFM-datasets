"""Link the second public-comparison batch to official file identities and study chronology."""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import requests


MGH="https://physionet.org/files/challenge-2018/1.0.0/"
IPA="https://physionet.org/files/psg-ipa/1.0.0/"
METHODS="https://physionet.org/content/psg-ipa/1.0.0/"


def fetch(url):
    r=requests.get(url,timeout=45)
    r.raise_for_status()
    return r.content


def sums(url):
    return {p.strip():h for h,p in (l.split(maxsplit=1) for l in fetch(url).decode().splitlines() if l.strip())}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan",type=Path)
    ap.add_argument("dataset_root",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    plan=json.loads(args.plan.read_bytes())
    targets=plan["targets"][64:128]
    assert len(targets)==64 and all(v["dataset_id"]=="PHYSIONET_2018" for v in targets)
    reg_path=args.dataset_root/targets[0]["current_source_registry"]
    binary=reg_path.read_bytes()
    assert all(v["current_source_registry"]==targets[0]["current_source_registry"] and
        v["current_source_registry_sha256"]==hashlib.sha256(binary).hexdigest() for v in targets)
    by_id={r["record_id"]:r for r in map(json.loads,binary.splitlines())}
    mh=sums(MGH+"SHA256SUMS.txt")
    def bind(v):
        rid=v["record_id"]
        row=by_id[rid]
        assert row["signal_sha256"]==v["current_source_signal_sha256"] and row["native_cache_sha256"]==v["sha256"]
        loc="training/"+rid+"/"
        for ext,h in row["source_file_sha256"].items():
            assert h==mh[loc+rid+ext]
        listing=fetch(MGH+loc).decode()
        line=next(l for l in listing.splitlines() if f'href="{rid}.mat"' in l)
        match=re.search(r"(\d{2}-\w{3}-\d{4})\s+\d\d:\d\d\s+(\d+)\s*$",line)
        assert match and match[1].endswith("2018")
        return dict(record_id=rid,source_mat_sha256=mh[loc+rid+".mat"],published_file_bytes=int(match[2]),
                    source_directory_mat_date=match[1],verified_source_file_hashes=len(row["source_file_sha256"]))
    with ThreadPoolExecutor(5) as pool:
        queries=list(pool.map(bind,targets))
    refs=[v for v in plan["baselines"] if v["canonical_key"][0]=="PSG_IPA"]
    registry=args.dataset_root/"experiment_ready/additional_v1/inference_registry.jsonl"
    by_key={r["record_id"]:r for r in map(json.loads,registry.read_bytes().splitlines()) if r["dataset_id"]=="PSG_IPA"}
    ih=sums(IPA+"SHA256SUMS.txt")
    ref_rows=[]
    for v in refs:
        r=by_key[v["canonical_key"][1]]
        assert v["source_descriptor"]["source_published_sha256"]==r["signal_sha256"]
        assert ih[r["source_file"]]==r["source_signal_sha256"] and v["expected_shape"]==r["normalized_shape"]
        ref_rows.append(dict(record_id=r["record_id"],source_edf=r["source_file"],source_sha256=r["source_signal_sha256"]))
    assert len(ref_rows)==len(by_key)==len({r["source_sha256"] for r in ref_rows})==20
    result=dict(source_manifest_urls=[MGH+"SHA256SUMS.txt",IPA+"SHA256SUMS.txt"],
                clinical_methods=METHODS,mgh_challenge="https://archive.physionet.org/challenge/2018/",
                queries=queries,psg_ipa_references=ref_rows,query_ordinal_range_zero_based=[64,127],
                batch_identity_scope="Links every possible MGH query and every possible PSG-IPA reference in batch 2 to its official cohort; individual identities of the six unresolved pairs are not assigned.",
                source_comparison="MGH signal files listed in 2018; the PSG-IPA study selected recordings from the HMC clinical 2019 acquisition pool. At study provenance level, different original recording nights.",
                waveform_pairs_newly_resolved=0,individual_participant_cross_cohort_identity_verified=False)
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(len(queries),len(ref_rows))


if __name__=="__main__":
    main()

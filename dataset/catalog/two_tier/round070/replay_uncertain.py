"""Recheck candidates affected by a resampled channel checksum difference using its independently rebuilt coverage."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import importlib.util
import json
import recover_pairs as rec

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("private_plans",type=Path);ap.add_argument("dataset",type=Path)
    ap.add_argument("first_screen",type=Path);ap.add_argument("output",type=Path)
    ap.add_argument("--source-cache",type=Path,help="reuse four complete reconstructed summaries from a prior run with observed_support")
    args=ap.parse_args()
    stage=json.loads(args.first_screen.read_bytes())
    def bound(path,h):
        raw=path.read_bytes()
        assert rec.digest(raw)==h
        return json.loads(raw)
    plan=bound(args.private_plans/"public_dedup_phase10_plan_v2.candidate.private.json",rec.PHASH)
    candidates=bound(args.private_plans/"additional396_metadata_inventory.private.json",rec.QHASH)
    source_by_id={r["row"]["record_id"]:r for r in candidates["queries"][64:128]}
    refs={tuple(v["canonical_key"]):v for v in plan["baselines"] if v["canonical_key"][0] in {"PSG_IPA","respiration_insomnia"}}
    path=args.dataset/"experiment_ready/remaining_v1/dedup_algorithm.py"
    assert rec.digest(path.read_bytes())==rec.ALGOHASH
    spec=importlib.util.spec_from_file_location("frozen_calc",path);algo=importlib.util.module_from_spec(spec);spec.loader.exec_module(algo)
    changed={q["key"] for q in stage["query_evidence"] if not all(q["exact_leads"])}
    def build(rid):
        row=source_by_id[rid]
        q=row['row'];raw=(args.dataset/q['current_source_registry']).read_bytes()
        assert rec.digest(raw)==q['current_source_registry_sha256']
        data=next(v for v in map(json.loads,raw.splitlines()) if v['record_id']==rid)
        return rec.query_data(row,data,algo)
    if args.source_cache:
        observed=json.loads(args.source_cache.read_bytes())
    else:
        with ThreadPoolExecutor(3) as pool: observed=list(pool.map(build,sorted(changed)))
    assert {r["key"] for r in observed}==changed
    by_id={v["key"]:v for v in stage["query_evidence"]}
    for v in observed:
        source=by_id[v["key"]]
        for k in ["raw_sha256","cache_sha256","reconstructed_cache_sha256","exact_leads","archived_template_sha256"]:
            assert v[k]==source[k]
        v["support"]=v["observed_support"]
    out=[];checked_again=[]
    for row in stage["references"]:
        affected={p["query"] for p in row["pairs"] if p["query"] in changed}
        out.extend(p for p in row["pairs"] if p["query"] not in changed)
        if affected:
            ref=refs[tuple(row["reference"])]
            assert row['sha256']==ref['source_sha256']
            test=rec.describe_ref(ref,[q for q in observed if q["key"] in affected],algo)
            assert {p["query"] for p in test["pairs"]}<=affected
            out.extend(test["pairs"])
            checked_again.append(dict(reference=ref['canonical_key'],queries=sorted(affected),pairs_retained=len(test['pairs'])))
    qids={p['query'] for p in out}
    summary=dict(pairs=out,queries_with_uncovered_lags=sorted(qids),reference_views=sorted({tuple(p['reference']) for p in out}),rechecked=checked_again,
        queries_with_a_converted_channel_discrepancy=sorted(changed),all_retained_query_full_arrays_byte_identical=all(all(by_id[k]["exact_leads"]) for k in qids),
        lag_occurrences=sum(p["unresolved_lag_occurrences"] for p in out),pair_count=len(out),full_reference_comparison_previously_performed=1630,
        newly_refetched_reference_scope=len(refs),source_query_count=len(by_id),new_final_admissions=0)
    args.output.write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
    print("updated pairs, lag positions, queries",len(out),summary["lag_occurrences"],sorted(qids))
if __name__=="__main__":main()

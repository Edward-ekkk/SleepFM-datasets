"""Rebuild both PSG-IPA scoring sessions on the signed-off H64 prediction timeline."""
import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ipa_panel"))
sys.path.insert(0, str(HERE.parent / "ipa"))
from compare_panel import metrics, ratio
from prepare_manual import verify_text, sha, dump, require


def read(path):
    return json.loads(path.read_bytes())


def bind(path, expected):
    require(hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected, str(path))


def digest(array, dtype):
    return hashlib.sha256(array.astype(dtype, copy=False).tobytes()).hexdigest()


def raw_labels(dataset, raw, scores_file):
    src = HERE.parent / "ipa"
    settings = read(src / "protocol.json")
    panel = read(HERE.parent / "ipa_panel/protocol.json")
    for path, key in [(src/"results.json", "source_result_sha256_lf"), (src/"source_audit.json", "source_audit_sha256_lf"),
                      (HERE.parent/"recheck/full_reconciliation.json", "full_training_reconciliation_sha256_lf")]:
        bind(path, panel[key])
    adapter_file = dataset / "experiment_ready/additional_v1/build_sources.py"
    reg = adapter_file.with_name("registry.jsonl")
    manifest = raw / "SHA256SUMS.txt"
    for p, k in [(adapter_file, "adapter_sha256"), (reg, "registry_sha256"), (manifest, "source_checksums_sha256"),
                 (dataset/"experiment_ready/common.py", "common_sha256")]:
        require(sha(p) == settings[k], str(p))
    require(sha(scores_file) == read(HERE/"protocol.json")["probabilities_sha256"], "score file")
    spec = importlib.util.spec_from_file_location("ipa_adapter", adapter_file)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    checks = {s.split(maxsplit=1)[1].lstrip("*"): s.split()[0] for s in manifest.read_text().splitlines()}
    previous = {r["record_key"]:r for r in read(src/"results.json")["records"]}
    audit = {r["record_id"]:r for r in read(src/"source_audit.json")["records"]}
    registry = {r["record_id"]:r for r in adapter.rows(reg) if r["dataset_id"]=="PSG_IPA" and r["task"]=="Resp_events"}
    roster = settings["eligible_nights"]
    names = ["auto:0"] + [f"{mode}:{i}" for mode in ("manual","semiauto") for i in range(1,13)]
    bundles = []
    with np.load(scores_file, allow_pickle=False) as vectors:
        require(set(roster) == set(registry) == set(vectors.files) == set(audit), "night roster")
        for rid in roster:
            row, old = registry[rid], audit[rid]
            source = raw / row["source_file"]
            require(sha(source) == checks[row["source_file"]] == old["source_signal_sha256"], "source PSG")
            with source.open("rb") as stream:
                stream.seek(168)
                clock = stream.read(16)
            plan_file = dataset / row["plan_path"]
            require(sha(plan_file) == row["plan_sha256"] == old["plan_sha256"], "registered plan")
            seconds = old["recording_seconds"]
            geometric = np.arange(900, seconds-900-80+1, 10, dtype=np.int64)
            refs = {r["reference"]:r["array_prefix"] for r in row["references"]}
            require(set(refs)==set(names), "25 registered references")
            contexts, target, files = [], [], []
            with np.load(plan_file, allow_pickle=False) as plan:
                starts = plan["input_starts_seconds"]
                keep = np.searchsorted(geometric, starts)
                require(np.array_equal(geometric[keep], starts), "input clock")
                for key in names:
                    mode, scorer = key.split(":")
                    stem = f"Resp_events/Annotations/{mode}/{rid}_{mode}"
                    if mode != "auto":
                        stem += "_scorer"+scorer
                    for ext in (".edf", ".txt"):
                        name = stem+ext
                        require(sha(raw/name) == checks[name], name)
                    annotations, origin, blocks = adapter.decimal_tals(raw/(stem+".edf"))
                    offsets = [Decimal(t) for t in blocks]
                    require(origin==clock and offsets and offsets[0]==0 and offsets==sorted(offsets)
                            and offsets[-1]<=seconds, "source annotation clocks: "+stem)
                    verify_text(raw/(stem+".txt"), origin, annotations)
                    context = sorted((r["label"],r["start_sample32"],r["end_sample32"]) for r in annotations
                                     if r["label"] in adapter.STAGES or r["label"] in {"Lights on","Lights off"})
                    contexts.append(context)
                    y = adapter.reference_plan(annotations, geometric, seconds*32)[0]["respiratory_target"]
                    require(np.array_equal(y[keep],plan[refs[key]+"respiratory_target"])
                            and np.array_equal(y[keep]>=0,plan[refs[key]+"center_event_all_known"]), stem)
                    target.append(y)
                    files.append(dict(reference=key, edf=checks[stem+".edf"], txt=checks[stem+".txt"], annotation_rows=len(annotations)))
            y = np.stack(target)
            frozen = previous[old["record_key"]]
            scores = vectors[rid]
            manual_known = (y[1:13,keep]>=0).all(axis=0)
            require(digest(starts[manual_known],"<i8")==frozen["common_center_starts_seconds_int64le_sha256"]
                    and scores.dtype==np.float32 and scores.shape==starts.shape and np.isfinite(scores).all()
                    and digest(scores,"<f4")==frozen["all_strict_probabilities_float32le_sha256"], "frozen score/clock binding")
            full_score = np.full(len(geometric), np.nan, dtype=np.float32)
            full_score[keep] = scores
            changes = []
            base = Counter(contexts[0])
            for key, context in zip(names, contexts):
                observed = Counter(context)
                if observed != base:
                    removed = list((base-observed).elements())
                    added = list((observed-base).elements())
                    same_times = sorted(x[1:] for x in added)==sorted(x[1:] for x in removed)
                    changes.append(dict(reference=key,removed=dict(Counter(x[0] for x in removed)),
                                        added=dict(Counter(x[0] for x in added)),same_epoch_boundaries=same_times))
            bundles.append((y,full_score))
            yield rid, y, full_score, dict(files=files, raw_psg_sha256=old["source_signal_sha256"],
                all_stages_and_lights_match=all(c==contexts[0] for c in contexts),
                context_differences_from_prefill=changes,
                known_sleep_mask_identical_for_all_25=bool(np.all((y>=0)==(y[0]>=0))),
                registered_plan_sha256=old["plan_sha256"])
    yield "pooled", np.concatenate([b[0] for b in bundles],axis=1), np.concatenate([b[1] for b in bundles]), None


def joint(y):
    auto, man, semi = y[0], y[1:13], y[13:]
    cube = np.bincount((4*auto+2*man+semi).ravel(), minlength=8).reshape(2,2,2)
    match = {}
    for i in (0,1):
        n = int(cube[i].sum())
        match[str(i)] = dict(ratings=n,manual=ratio(int(cube[i,i,:].sum()),n),
                             assisted=ratio(int(cube[i,:,i].sum()),n))
    votes = np.stack([x.sum(axis=0) for x in (man,semi)])
    m,a = votes >= 7
    return dict(windows=y.shape[1], manual_assisted_majority_00_01_10_11=np.bincount(2*m+a,minlength=4).tolist(),
                six_vote_ties_manual_assisted=(votes==6).sum(axis=1).tolist(),prefill_manual_assisted=cube.tolist(),
                agreement_by_prefill=match)


def evaluate(y, scores, cutoff):
    known = (y>=0).all(axis=0)
    valid = known & np.isfinite(scores)
    s = scores[valid]
    result = dict(geometric=len(scores), signal_valid=int(np.isfinite(scores).sum()),
                  known_before_quality=dict(prefill=int((y[0]>=0).sum()),manual=int((y[1:13]>=0).all(axis=0).sum()),
                                            assisted=int((y[13:]>=0).all(axis=0).sum())),
                  common_known=joint(y[:,known]), common_scored=joint(y[:,valid]))
    full, strict = y[:,known], y[:,valid]
    def score(ref, all_positive):
        m=metrics(ref, s>=cutoff, s)
        m.update(all_known_positive=all_positive, positive_missing_input=all_positive-m["positive_windows"],
                 detected_over_all_positive=ratio(m["tp"],all_positive))
        return m
    def pair(f1,f2,y1,y2):
        ms=[score(ref,int(whole.sum())) for ref,whole in ((y1,f1),(y2,f2))]
        delta={k:(None if any(v[k] is None for v in ms) else ms[1][k]-ms[0][k])
               for k in ("positive_f1","recall","average_precision")}
        return dict(manual=ms[0],assisted=ms[1],assisted_minus_manual=delta)
    result["majority"]=pair(*(x[i:j].sum(axis=0)>=7 for x in (full,strict) for i,j in ((1,13),(13,25))))
    readers = [dict(reader=i,**pair(full[i],full[i+12],strict[i],strict[i+12])) for i in range(1,13)]
    result["readers"]=readers
    deltas={}
    for k in ("positive_f1","recall","average_precision"):
        vals=[r["assisted_minus_manual"][k] for r in readers if r["assisted_minus_manual"][k] is not None]
        deltas[k]=dict(defined=len(vals),min=min(vals) if vals else None,median=float(np.median(vals)) if vals else None,max=max(vals) if vals else None)
    result["within_reader_differences"]=deltas
    return result


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("dataset","raw","scores","output"):
        p.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    cutoff=read(HERE.parent/"ipa/protocol.json")["cutoff"]
    prior=read(HERE.parent/"ipa_panel/results.json")
    result=dict(threshold=cutoff,checkpoint=prior["frozen_checkpoint_sha256"],protocol_sha256=sha(HERE/"protocol.json"),records=[])
    for rid,y,s,files in raw_labels(args.dataset.resolve(),args.raw,args.scores):
        v=evaluate(y,s,cutoff)
        if files is None:
            result["pooled"]=v
            manual=prior["pooled"]["full_panel"]["strict_majority"]
            for k in ("tp","fp","fn","tn","all_known_positive","average_precision","positive_f1"):
                require(v["majority"]["manual"][k]==manual[k],"published manual comparator "+k)
        else:
            result["records"].append(dict(record_id=rid,source_audit=files,**v))
        print(rid, v["common_known"]["windows"],v["common_scored"]["windows"],flush=True)
    dump(args.output,result)

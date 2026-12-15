"""Recheck the frozen fit's thermal overlays on the authorized Unix host only.

Inputs: the private SHHS plan directory, frozen release directory and the
hash-bound reference algorithm. No labels or model predictions are used.
The old run is opened read-only. Each new result is checkpointed in a separate
private directory. Only the aggregate printed on stdout is for publication.
"""
import os
for key in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"
import argparse
from collections import Counter
import fcntl
from hashlib import sha256
import importlib.util
import json
import multiprocessing as mp
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import numpy as np

MANIFEST = "84a0010ee7bf16fcb3ddeb01d429efb641d245db222038991b46c55add80f9c8"
POOL = "295d23305f2853dac0add23020b25b9a078b9c20d4c098bd542763c62afd553d"
PLAN = "8fca4271dab0aee79b999d78723196a23f75075f8bc3504c57a6f2f056174361"
PARENT = "d470181f55a2b36009d22ece8c0b3ce25d37631a254735e3fabea58446d49372"
RUN = "3a1c305cffa2ddb918f036c9b91778f1e84cdbde133342b25ec11e123340b49d"
CODE = "d3a20a7ee32e9600afa189848490785fff3c36e22e47ab323b611eef0f24f9e4"
ALGO = "d6d24b95600a59b7244a9a68193ff7bb46a2a9ca56c191c0273ef7e4bc492f16"
VERSION = "overlay_replay_v1"


def read_json(path, signature):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == signature
    return json.loads(data)


def signature(path):
    st = path.stat()
    return st.st_size, st.st_mtime_ns


def bind(args):
    global engine, ctx, corrections, templates, fingerprints, target
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    root = args.plan_directory.resolve()
    assert "private_dedup" in root.parts and not any((p/".git").exists() for p in [root,*root.parents])
    src = root/"code"/("shhs_dedup_extension_"+CODE[:16]+".py")
    assert sha256(src.read_bytes()).hexdigest() == CODE
    spec = importlib.util.spec_from_file_location("bound_screen", src)
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    engine.check_worker_resources(args.workers)
    cfg = SimpleNamespace(plan=root/"plan.json", plan_sha256=PLAN, registry=root/"registry.jsonl",
                          algorithm=args.algorithm, algorithm_sha256=ALGO, expected_targets=1108,
                          expected_baselines=8080, batch_size=64, output=root/"runs")
    ctx = engine.context(cfg)
    assert ctx["run_id"] == RUN and ctx["plan"]["current_SHHS_manifest_sha256"] == PARENT
    assert ctx["bound"] == engine.read_json(ctx["run"]/"run_identity.json")
    man = read_json(args.release/"data/MANIFEST.json", MANIFEST)
    pool = read_json(args.release/"models/respiratory/checkpoints/TRAINING_POOL.json", POOL)
    assert pool["identity"]["data_manifest_sha256"] == MANIFEST
    rows = [r for r in man["rows"] if r["status"] == "READY" and r["usage_role"] == "train"]
    assert len(rows) == 6173 and sorted({r["canonical_person_id"] for r in rows}) == pool["train_people"]
    assert len(pool["train_people"]) == 4316
    refs = {t["record_key"]: i for i,t in enumerate(ctx["baselines"])}
    corrections = {}
    seen = set()
    for row in rows:
        cohort = row["cohort"].lower()
        rid = str(row["record_id"]).lower().removeprefix(cohort+"-")
        idx = refs[cohort+":"+rid]
        assert idx not in seen
        seen.add(idx)
        base = ctx["baselines"][idx]
        sig = row["source_hdf_signature"]
        assert Path(sig["path"]).resolve() == Path(base["source_path"]).resolve()
        assert (sig["size"], sig["mtime_ns"]) == (base["source_size"],base["source_mtime_ns"])
        correction = row.get("flow_override")
        if correction is not None:
            assert correction["reason"] == "legacy_flow_alias_preempted_verified_thermal_AIRFLOW"
            assert correction["raw_channel"] == 1 and correction["sensor_type"] == "thermal_oronasal"
            assert correction["raw_time_origin_seconds"] == 0 and correction["observation_offset_seconds"] == 900
            assert correction["approved_name"].strip().upper() == "AIRFLOW"
            assert correction["original_name"].strip().upper() in ("AUX","NEWAIR","NEW AIR")
            corrections[idx] = row
    assert len(seen) == 6173 and len(corrections) == 472
    templates = []
    for j in range(18):
        batch = engine.load_batch(ctx, j)
        ctrl = engine.read_json(ctx["run"]/"controls"/("%04d.json"%j))
        assert ctrl["status"] == "PASS" and ctrl["identity"]["batch_sha256"] == batch["batch_sha256"]
        assert ctrl["identity"]["run_id"] == RUN
        assert ctrl["identity"]["control_version"] == "native_full_lags_verified_memory_phase10_v3"
        for a in batch["native"]:
            a.flags.writeable = False
        templates.append(batch)
    assert sum(len(t["ordinals"]) for t in templates) == 1108
    fingerprints = Counter()
    for j,t in enumerate(ctx["targets"]):
        r = engine.bound_receipt(ctx,"targets",j,t,"TARGET_VERIFIED")
        fingerprints[(engine.digest(r["full_channel_sha256"]),tuple(r["shape"]))] += 1
    target = root/"thermal_overlay_audit"/(VERSION+"_"+args.script_hash)
    assert target.resolve().is_relative_to(root)
    target.mkdir(mode=0o700, parents=True, exist_ok=True)


def path_for(idx):
    return target/("%06d.json"%idx)


def perform(idx):
    row = corrections[idx]
    base = ctx["baselines"][idx]
    receipt = engine.bound_receipt(ctx, "baseline_cache", idx, base, "BASELINE_CACHE_VERIFIED", ("features",))
    assert receipt and receipt["ordinal"] == idx
    path = path_for(idx)
    ident = dict(run=RUN, manifest=MANIFEST, pool=POOL, code=CODE, algorithm=ALGO, row=engine.digest(row),
                 baseline=engine.digest(base), baseline_receipt=engine.digest(receipt),
                 batches=[b["batch_sha256"] for b in templates], version=VERSION)
    if path.is_file():
        doc = json.loads(path.read_bytes())
        assert doc["digest"] == engine.digest(doc["result"]) and doc["result"]["identity"] == ident
        return idx
    x = engine.verified_memory_array(base, receipt).copy()
    co = row["flow_override"]
    op = Path(co["raw_path"])
    osig = co["raw_signature"]
    assert op.resolve() == Path(osig["path"]).resolve()
    before = signature(op)
    assert before == (osig["size"], osig["mtime_ns"]) and engine.sha(op) == co["raw_sha256"]
    raw = np.load(op, mmap_mode="r", allow_pickle=False)
    assert raw.dtype == np.float32 and raw.shape == (4, round(32*float(row["recording_seconds"])))
    start = 900*32
    assert x.shape[1]+start <= raw.shape[1]
    new_flow = raw[1,start:start+x.shape[1]]
    changed = int(np.count_nonzero(x[0].view("<u4") != new_flow.view("<u4")))
    assert changed > 0
    x[0] = new_flow
    x.flags.writeable = False
    assert signature(op) == before
    hashes = {c:engine.array_sha(x[k]) for k,c in enumerate(engine.CHANNELS)}
    assert all(hashes[c] == receipt["channel_sha256"][c] for c in engine.CHANNELS[1:])
    same = fingerprints[(engine.digest(hashes), tuple(x.shape))]
    _, features = ctx["algo"].signal_features(x)
    with np.load(receipt["features_path"],allow_pickle=False) as data:
        assert np.array_equal(features,data["features_1Hz"],equal_nan=True)
    hits = []
    checked = 0
    for b in templates:
        ctx["algo"].FFT_CACHE.clear()
        b["cache"] = ctx["algo"].ExactLagFFTCache(mode="full")
        expected = engine.screen_identity(ctx, b, idx, receipt)
        old = engine.validate_screen_result(engine.screen_result_path(ctx,b["batch"],idx), expected)
        assert old is not None and not old["candidates"]
        peaks = engine.all_coarse(ctx,b,features)
        assert len(peaks) == old["coarse_peaks"]
        result, n = engine.verify(ctx,b,peaks,x.shape[1],lambda lo,hi:x[:,lo:hi],base["trim_seconds"])
        assert n == len(peaks)
        checked += n
        hits.extend(result)
        b["cache"] = None
    engine.source_stat(base)
    assert signature(op) == before
    result = dict(identity=ident, exact_matches=same, compared=x.shape[1], changed=changed,
                  peaks=checked, hits=hits, queries=1108, batches=len(templates))
    payload = json.dumps(dict(result=result,digest=engine.digest(result)),allow_nan=False).encode()
    with tempfile.NamedTemporaryFile(dir=target,delete=False) as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(handle.name,path)
    return idx


def main(args):
    os.umask(0o077)
    bind(args)
    lock = (target/"check.lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
    keys = sorted(corrections)
    if args.smoke:
        keys = keys[:1]
    with mp.get_context("fork").Pool(args.workers) as pool:
        for i,_ in enumerate(pool.imap_unordered(perform,keys),1):
            if i%25 == 0:
                print("completed", i, file=sys.stderr,flush=True)
    counts = Counter()
    chain = sha256()
    for idx in keys:
        buf = path_for(idx).read_bytes()
        chain.update(sha256(buf).digest())
        doc = json.loads(buf)
        result = doc["result"]
        assert engine.digest(result) == doc["digest"]
        assert result["queries"] == 1108 and result["batches"] == 18
        counts.update({k:result[k] for k in ("exact_matches","changed","compared","peaks","queries")})
        counts["review_peaks"] += len(result["hits"])
        counts["strong_peaks"] += sum(bool(t["strong_candidate"]) for t in result["hits"])
    if not args.smoke:
        assert counts["queries"] == 472*1108 and counts["compared"] == 423796800
        assert counts["changed"] == 423796799
    print(json.dumps(dict(version=VERSION, source_sha256=args.script_hash, frozen_run=RUN,
                          scope="probe" if args.smoke else "all_fit_flow_overrides", records=len(keys),
                          target_records=1108, aggregate=dict(counts), receipt_chain_sha256=chain.hexdigest(),
                          private_inputs_exported=False, status="review_required" if counts["review_peaks"] or
                          counts["exact_matches"] else "no_threshold_hit")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("plan_directory",type=Path)
    p.add_argument("release",type=Path)
    p.add_argument("algorithm",type=Path)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--script-hash",default=None)
    args = p.parse_args()
    expected = globals().get("VERIFIED_SOURCE_SHA256")
    if expected is None:
        expected = sha256(Path(__file__).read_bytes()).hexdigest()
    if args.script_hash:
        assert args.script_hash == expected
    args.script_hash = expected
    main(args)

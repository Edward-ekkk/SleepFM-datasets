"""Compare distinct recording keys in a frozen public-reference inventory at their full stored extent."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import time
from urllib.parse import quote
from urllib.request import urlopen

import numpy as np

ROLES = ("Flow", "SpO2", "Thor", "Abdo")
PLAN_HASH = "df137ef979f265c1949cc2d344e3887e1635acc5d812c6cf2c868b52e41baf7f"
QUERY_HASH = "64f63dbfc33f41831bbe1579c375c934a65b449e4e35bc45a7021d603affa917"
REGISTRY_HASH = "190d41860106edb3d3a08a2908b60add218d5b148664810a6ca296280f49e476"
REVISION = "ad3aed2c4639a6487837166955fc1adde6cd4dc9"


def digest(b):
    return sha256(b).hexdigest()


def checked_json(path, expected):
    raw = path.read_bytes()
    assert digest(raw) == expected
    return json.loads(raw)


def four(hashes):
    assert set(hashes) == set(ROLES) and all(len(v) == 64 for v in hashes.values())
    return tuple(hashes[k] for k in ROLES)


def payload_path(ref):
    site, record = ref["canonical_key"]
    if site == "iSLEEPS":
        return f"derived/isleeps_combined/{record}.npz"
    groups = {"respiration_insomnia": "additional_v1", "PSG_IPA": "additional_v1",
              "OSASUD": "remaining_v1", "pediatric_psg9": "remaining_v1"}
    return f"experiment_ready/{groups[site]}/signals/{site}/{record}.npz"


def public_fingerprints(ref):
    path = payload_path(ref)
    url = f"https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/{REVISION}/dataset/{quote(path)}"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                payload = response.read()
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 + attempt)
    source_hash = ref["source_descriptor"]["source_published_sha256"]
    assert digest(payload) == source_hash
    with np.load(BytesIO(payload), allow_pickle=False) as data:
        values = data["x"].astype("<f4")
        valid = data["signal_valid_1s"]
    assert list(values.shape) == ref["expected_shape"]
    # One previously used reader stored SpO2 as a fraction. Accept only a byte-identical
    # reconstruction of the comparison archive, including the validity-mask array.
    for factor in (1, 100):
        x = values.copy()
        x[1] *= factor
        repacked = BytesIO()
        np.savez_compressed(repacked, x=x, signal_valid_1s=valid)
        if digest(repacked.getvalue()) == ref["source_sha256"]:
            return ref["storage_ordinal"], tuple(digest(s.tobytes()) for s in x), dict(
                path=path, source_sha256=source_hash, comparison_sha256=ref["source_sha256"],
                oxygen_multiplier=factor, original_bytes=len(payload))
    raise ValueError(f"Could not reproduce archived comparison bytes for {path}")


def compare(private, datasets, out):
    plan = checked_json(private / "public_dedup_phase10_plan_v2.candidate.private.json", PLAN_HASH)
    inventory = checked_json(private / "additional396_metadata_inventory.private.json", QUERY_HASH)
    registry = (datasets / "experiment_ready/training_ready_v2/registry.jsonl").read_bytes()
    assert digest(registry) == plan["registry_sha256"] == REGISTRY_HASH
    assert plan["targets"] == inventory["current_plan_targets"]
    queries = inventory["queries"]
    refs = plan["baselines"]
    assert len(queries) == 1108 and len(refs) == 1630
    assert len({r["storage_ordinal"] for r in refs}) == len(refs)
    keys = {r["record_key"] for r in map(json.loads, registry.splitlines())}
    query_hashes = {}
    canonical = {}
    for i, q in enumerate(queries):
        row, receipt = q["row"], q["receipt"]
        assert row["record_key"] in keys and q["ordinal"] == receipt["ordinal"] == i
        assert receipt["identity"]["record_key"] == row["record_key"] and receipt["status"] == "TARGET_VERIFIED"
        assert receipt["native_cache_sha256"] == row["sha256"] and receipt["shape"] == row["expected_shape"]
        assert row["fs"] == 32 and row["channel_order"] == list(ROLES)
        assert row["sha256"] not in query_hashes
        query_hashes[row["sha256"]] = four(receipt["full_channel_sha256"])
        canonical[tuple(row["canonical_key"].split(":", 1))] = i
    assert len(canonical) == len(keys)
    tied = defaultdict(list)
    refkeys = Counter()
    for r in refs:
        assert r["channel_order"] == list(ROLES) and r["fs"] == 32
        refkeys[tuple(r["canonical_key"])] += 1
        tied[tuple(r["expected_shape"])].append(r)
    relevant = {}
    for q in queries:
        target = q["row"]
        key = tuple(target["canonical_key"].split(":", 1))
        for r in tied[tuple(target["expected_shape"])]:
            if tuple(r["canonical_key"]) != key:
                relevant[r["storage_ordinal"]] = r
    native = {}
    for p in (datasets / "experiment_ready").glob("event2000_*/registry.jsonl"):
        for row in map(json.loads, p.read_bytes().splitlines()):
            if row.get("native_cache_sha256") and row.get("source_channel_sha256"):
                native[row["native_cache_sha256"]] = (row["normalized_shape"], four(row["source_channel_sha256"]))
    ref_hashes = {}
    to_download = []
    for n, r in relevant.items():
        sha = r["source_sha256"]
        if sha in query_hashes:
            ref_hashes[n] = query_hashes[sha], "same_cache_as_query"
        elif sha in native:
            shape, hashes = native[sha]
            assert shape == r["expected_shape"]
            ref_hashes[n] = hashes, "native_cache_and_channel_hashes"
        else:
            assert r["array_format"] == "npz", r["record_key"]
            to_download.append(r)
    checks = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for n, fingerprints, receipt in pool.map(public_fingerprints, to_download):
            ref_hashes[n] = fingerprints, "public_npz_reproduced"
            checks.append(receipt)
    results = []
    for q in queries:
        t = q["row"]
        key = tuple(t["canonical_key"].split(":", 1))
        same_key = refkeys[key]
        same_body = [r for r in refs if r["source_sha256"] == t["sha256"]]
        assert all(tuple(r["canonical_key"]) == key for r in same_body)
        methods = Counter()
        matches = []
        for r in tied[tuple(t["expected_shape"])]:
            if tuple(r["canonical_key"]) == key:
                continue
            hashes, method = ref_hashes[r["storage_ordinal"]]
            methods[method] += 1
            if hashes == query_hashes[t["sha256"]]:
                matches.append(r["record_key"])
        results.append(dict(record_key=t["record_key"], dataset_id=t["dataset_id"],
            canonical_reference_views=same_key, byte_identical_reference_views=len(same_body),
            other_key_different_shape=len(refs)-same_key-sum(methods.values()),
            other_key_same_shape=dict(methods), other_key_full_array_matches=matches))
    totals = Counter()
    for r in results:
        totals.update(r["other_key_same_shape"])
    summary = dict(queries=len(queries), reference_views=len(refs), canonical_reference_keys=len(refkeys),
        reference_views_by_source=dict(Counter(r["canonical_key"][0] for r in refs)),
        self_views=sum(r["canonical_reference_views"] for r in results),
        identical_container_self_pairs=sum(r["byte_identical_reference_views"] for r in results),
        different_key_different_shape_pairs=sum(r["other_key_different_shape"] for r in results),
        different_key_same_shape_pairs=sum(totals.values()), same_shape_methods=dict(totals),
        different_key_full_array_matches=sum(len(r["other_key_full_array_matches"]) for r in results),
        within_queries_distinct_whole_signal_hashes=len(set(query_hashes.values())),
        receipts_source=dict(frozen_public_plan=PLAN_HASH, query_receipt_inventory=QUERY_HASH,
                             candidate_registry=REGISTRY_HASH, public_revision=REVISION),
        downloaded_published_npz=checks, new_original_records=0, new_strict_admissions=0)
    assert summary["self_views"]+summary["different_key_different_shape_pairs"]+sum(totals.values()) == len(refs)*len(queries)
    out.mkdir(exist_ok=True, parents=True)
    (out/"public_reference_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8",newline="\n")
    (out/"public_reference_by_record.jsonl").write_text("".join(json.dumps(r)+"\n" for r in results),encoding="utf8",newline="\n")
    print({k:v for k,v in summary.items() if k not in ("downloaded_published_npz","receipts_source")})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("private_receipt_dir",type=Path)
    cli.add_argument("dataset_dir",type=Path)
    cli.add_argument("output_dir",type=Path)
    args = cli.parse_args()
    compare(args.private_receipt_dir,args.dataset_dir,args.output_dir)

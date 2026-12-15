"""Reconcile all first-pass continuity exceptions without redistributing waveforms."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads((HERE/p).read_text(encoding="utf8"))


def calculate():
    if not __debug__:
        raise RuntimeError("Use assertions")
    doc = read("gap_audit.json")
    for name, digest in doc["source_hashes"].items():
        path = {"trace":"trace.py", "bound_missing.py":"../round087/bound_missing.py",
                "audit_first.py":"../round088/audit_first.py"}.get(name,name)
        data = (HERE/path).read_text(encoding="utf8").encode()
        assert hashlib.sha256(data).hexdigest() == digest, path
    with (HERE/"progress.csv").open(encoding="utf8") as f:
        roster = list(csv.DictReader(f))
    counts = {int(r["public_ordinal"]):int(r["other_key_insufficient_pairs"])
              for r in roster if int(r["other_key_insufficient_pairs"] or 0)}
    blocks = read("../round107/gaps.json")
    for j in (109,110,111,112):
        blocks.extend(t["gaps"] for t in read(f"../round{j}/checks.json"))
    blocks.extend(t["gaps"] for t in read("checks.json"))
    prior = Counter()
    for group in blocks:
        for r in group["pairs"]:
            assert r["native_support"]["reference_only_lacks_support"] == r["unique_lags"]
            prior[group["batch"],r["query_source"],tuple(r["reference"]),
                  r["original_lag_occurrences"],r["unique_lags"]] += 1
    pairs = doc["pairs"]
    assert Counter((z["batch"],z["source"],tuple(z["reference"]),z["occurrences"],z["n"])
                   for z in pairs) == prior
    assert Counter(z["ordinal"] for z in pairs) == counts
    assert len({(z["ordinal"],tuple(z["reference"])) for z in pairs}) == len(pairs) == 56
    metrics = Counter()
    peaks = [0.,0.,0.]
    err = 0.
    originals = doc["originals"]
    measured_queries = set()
    for z in pairs:
        k = z["ordinal"]
        assert k//64 == z["batch"] and roster[k]["dataset_id"] == z["source"]
        key = z["reference"][1]
        if key in originals:
            assert originals[key]["masked_f64_sha256"] == z["ref"]["sha"]
        if k == 45:
            assert originals["edge"]["masked_f64_sha256"] == z["query"]["sha"]
        assert z["lags"] == [t["limits"] for t in z["standard"]]
        assert z["n"] == sum(b-a for a,b in z["lags"])
        metrics.update(lags=z["n"], occurrences=z["occurrences"])
        starts = possible = tail = 0
        for t in z["standard"]:
            lo,hi = t["limits"]
            n = sum(z["query"]["width"]+d-19200+1 for d in range(lo,hi))
            core = t["finite_region"]
            edge = t["edge"] or {}
            assert n == t["starts"] == core["starts"]+edge.get("starts_over_lags",0)
            starts += n
            possible += core["not_excluded_single"]
            assert core["not_excluded_double"] == 0
            if edge:
                assert k == 45 and edge["noncoincident_unresolved_lead_windows"] == 0
                tail += edge["unresolved_at_095"]["distinct_lags"]
                metrics["edge_double"] += edge["unresolved_at_0995_two_leads"]["distinct_lags"]
        metrics.update(starts=starts, finite_single=possible, edge_single=tail)
        if not (possible or tail):
            assert "measured" not in z
            metrics["bounded_pairs"] += 1
            continue
        metrics["finite_trigger_pairs" if possible else "edge_trigger_pairs"] += 1
        measured_queries.add(k)
        assert len(z["measured"]) == 3 and sum(t["starts"] for t in z["diagnostic_bound"]) == starts
        metrics.update(measured_pairs=1, measured_starts_per_lead=starts, measured_lags=z["n"])
        for i,v in enumerate(z["measured"]):
            assert v["lags"] == v["directly_rechecked"] == z["n"] and v["starts"] == starts
            assert v["flat"] == v["lags_at_least_095"] == 0 and v["max_abs_direct"] < .95
            metrics["direct_rechecks"] += v["directly_rechecked"]
            peaks[i] = max(peaks[i],v["max_abs_direct"])
            err = max(err,v["max_difference"])
    assert metrics["measured_pairs"] == 18 and metrics["lags"] == 51162 and err < 1e-8
    return dict(through_round=113, queries=len(counts),pairs=len(pairs), **metrics,
                diagnostic_queries=len(measured_queries),max_abs_r=dict(zip(("flow","thorax","abdomen"),peaks)),
                max_abs_error=err,rechecked_bytes=sum(x["bytes"] for x in originals.values()),
                changes_to_formal_holds=0)


if __name__ == "__main__":
    actual = calculate()
    assert actual == read("gap_summary.json")
    print(actual)

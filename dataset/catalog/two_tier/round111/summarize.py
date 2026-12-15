"""Cross-check the public quality tables, including an alternative descriptive cut.

Only requires the accompanying tables and the Python standard library.
No model inputs or scores are changed.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(name):
    return json.loads((HERE / name).read_bytes())

def summarize():
    if not __debug__:
        raise ValueError("Enable assertions")
    duration = load("duration.json")
    quality = load("quality.json")
    data = load("impact.json")
    inputs = load("inputs.json")
    with (HERE / "progress.csv").open(encoding="utf8") as f:
        ledger = list(csv.DictReader(f))
    assert len({r["edf"] for r in inputs}) == len({r["signal"] for r in inputs}) == 31
    assert len(inputs) == len(duration["records"]) == len(data) == quality["records"]
    bins = ("none", "single", "2_to_31", "32_to_319", "320_or_more")
    for i, (meta, detail, stats) in enumerate(zip(inputs, data, duration["records"]), 1077):
        assert i == meta["ordinal"] == detail["public_ordinal"] == stats["ordinal"]
        row = ledger[i]
        assert int(row["public_ordinal"]) == i and row["dataset_id"] == "isleeps_combined"
        assert int(row["supervised_windows"]) == detail["known_before"]
        assert int(row["positive_windows"]) == detail["positive_before"]
        for ch, spec in meta["channels"].items():
            obs = detail["observed"][ch]
            assert obs["upper"] + obs["lower"] == spec["samples"]
        for k in ("positive", "negative", "unknown"):
            assert sum(stats["windows"][b][k] for b in bins) == detail[k + "_before"]
            assert stats["windows"]["none"][k] == detail[k + "_after"]
        assert detail["known_before"] - detail["known_after"] == (
            detail["removed_known_target_hit"] + detail["removed_known_context_only"])
    assert {k: sum(r[k] for r in data) for k in quality["totals"]} == quality["totals"]
    for b in bins:
        for k, n in duration["total"][b].items():
            assert n == sum(x["windows"][b][k] for x in duration["records"])
    result = {}
    for name, allowed in (("original", bins), ("exclude_any_endpoint", bins[:1]),
                          ("exclude_runs_ge_one_second", bins[:3])):
        totals = dict(input_windows=0, known=0, positive=0, negative=0, unknown=0,
                      records_losing_known=0, numeric_pass=0)
        for row, info in zip(duration["records"], data):
            counts = {k: sum(row["windows"][b][k] for b in allowed)
                      for k in ("positive", "negative", "unknown")}
            known = counts["positive"] + counts["negative"]
            inputs = known + counts["unknown"]
            passed = known >= 1440 and 5 * inputs >= 4 * info["geometric"] and 5 * known >= 4 * inputs
            if name == "exclude_any_endpoint":
                assert passed == info["numeric_pass_if_applied"]
            totals["known"] += known
            totals["input_windows"] += inputs
            totals["records_losing_known"] += int(known < info["known_before"])
            totals["numeric_pass"] += int(passed)
            for k, n in counts.items():
                totals[k] += n
        result[name] = totals
    assert result["original"]["numeric_pass"] == 31
    assert result["exclude_any_endpoint"]["numeric_pass"] == quality["would_pass"]
    return result

if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))

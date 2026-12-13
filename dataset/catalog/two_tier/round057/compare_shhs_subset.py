"""Exact-view comparison against the SHHS supplemental reference subset.

Supply the private validation directory, public dataset directory and output directory.
This excludes the separate main SHHS reference bank. No private rows are exported.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"round056"))
from compare_exact_views import CHANNELS, checked_bytes, compare_plan


INPUTS = {
    "existing396_plan.candidate.private.json": "e0e66d07d259e2f9dc3f903fb9aaf41e2881410198b079734623beafc2737a22",
    "missing145_flow_views.private.json": "fb9c4e134876f425b63baf5dd0051fb7efe8a5a4bd5b87f48bebb9d803a81d1f",
    "serial145_all_receipt_index.private.json": "f610f3227f53bc3a8dd17df678e78b3d719d988f4ca46388337467d881db47a4",
    "full541_coverage_manifest.candidate.private.json": "d5990d6f905e2fa292baa6ce0bc28cbf46cd896a2f2662656fca5456236e45cc",
}


def assemble(root):
    def load(name):
        return json.loads(checked_bytes((root/name).read_bytes(), INPUTS[name]))
    plan = load("existing396_plan.candidate.private.json")
    for ref in plan["baselines"]:
        ref["previous_channel_sha256"] = ref["source_channel_sha256"]
    known = {r["record_key"] for r in plan["baselines"]}
    groups = load("full541_coverage_manifest.candidate.private.json")["raw_content_groups_preserving_every_alias"]
    assert len(groups) == len({g["raw_sha256"] for g in groups}) == 363
    assert len({a for g in groups for a in g["record_aliases"]}) == 364
    assert known == {k for g in groups for k in g["existing_view_keys"]}
    missing = {r["raw_sha256"]:r for r in load("missing145_flow_views.private.json")["rows"]}
    assert len(missing) == 145
    assert {r["comparison_view_key"] for r in missing.values()} == {k for g in groups for k in g["pending_view_keys"]}
    for record in load("serial145_all_receipt_index.private.json")["records"]:
        body = (root/"serial145_complete_actual"/record["receipt_filename"]).read_bytes()
        receipt = json.loads(checked_bytes(body, record["receipt_sha256"]))
        row = missing.pop(receipt["raw_sha256"])
        assert receipt["record_key"] == row["original_record_key"] and receipt["source_row_sha256"] == row["source_row_sha256"]
        assert receipt["role"] == "comparison_only" and receipt["shared_three_channel_hashes_equal"]
        view, = receipt["variant_results"]
        assert view["full_readback_exact_equal"] and view["independent_representation_exact_equal"]
        assert view["output_sha256"] == record["output_sha256"] and view["candidate_index"] == row["missing_flow_candidate"]["index"]
        assert view["channel_order"] == CHANNELS and view["shape"] == row["expected_shape"] == record["shape"]
        assert view["candidate_label"] == row["missing_flow_candidate"]["label"] == "AIRFLOW"
        assert view["original_clock_interval_seconds"] == record["original_clock_interval_seconds"] == row["original_clock_interval_seconds"]
        assert view["fs"] == 32 and view["trim_seconds"] == 900
        plan["baselines"].append(dict(record_key=row["comparison_view_key"], fs=view["fs"], dtype="float32",
            trim_seconds=view["trim_seconds"], expected_shape=view["shape"], channel_keys=[c+"/signal_samples" for c in CHANNELS],
            previous_channel_sha256=view["channel_sha256"], cohort=row["source_record"]["cohort"]))
    assert not missing and len(plan["baselines"]) == 541
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private_dir","dataset_dir","output_dir"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    plan = assemble(args.private_dir)
    cohorts = Counter(r["cohort"] for r in plan["baselines"])
    assert set(cohorts)=={"shhs1","shhs2"}
    digest = sha256(json.dumps(INPUTS,sort_keys=True).encode()).hexdigest()
    rows,summary = compare_plan(plan,args.dataset_dir,cohorts,digest)
    summary["input_receipt_set_sha256"] = summary.pop("plan_sha256")
    summary.update(input_sha256=INPUTS,reference_file_aliases=364,unique_raw_contents=363,
                   outside_scope="Main SHHS bank of 8,080 bound reference records; arbitrary alignment and participant identity.")
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/"shhs_exact_views.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8",newline="\n")
    (args.output_dir/"shhs_exact_by_record.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf8",newline="\n")
    print(summary["overall"],cohorts)

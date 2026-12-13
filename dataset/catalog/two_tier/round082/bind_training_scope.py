"""Bind the actual frozen respiratory fit to archived source, training and duplicate-screen receipts.

Run with the private workspace root and public SleepFM-datasets checkout as arguments.
Output contains aggregate counts and checksums only.
"""
import argparse
import hashlib
import json
from pathlib import Path


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def run(root, public):
    model=root/"outputs/ahi_external_20261205/spain_india/private/model"
    audits=root/"baseline_reproduction/reviews"
    history=root/"outputs/dataset_acquisition_20261129/event2000/training_readiness_v2_20261202"
    d=audits/"20261119_unified_protocol_repair_v1/inventory_matched/evidence/timebase/data"
    cat=public/"dataset/catalog/two_tier"
    paths={
        "model_release":model/"SOURCE_RELEASE.json","model_config":model/"CONFIG.json","evaluation_identity":model/"evaluation/IDENTITY.json",
        "respiratory_checkpoint":model/"models/respiratory/checkpoints/best_model.pt","respiratory_decoder":model/"models/respiratory/checkpoints/DECODER.json",
        "input_reader":model/"code/timebase_window_current_v1/data.py","input_preparation":model/"code/timebase_window_current_v1/prepare.py",
        "data_admission":d/"DATA_ADMISSION.json","label_input_audit":d/"LABEL_INPUT_AUDIT.json","fitted_source_binding":d/"SOURCE_BINDING.json",
        "training_pool_audit":audits/"20261207_ahi_selection_control_v1/TRAINING_POOL_AUDIT.json",
        "population_equality_audit":audits/"20261119_unified_protocol_repair_v1/inventory_matched/TRAINING_POPULATION_COMPARISON.json",
        "model_manifest_inspection":audits/"20261205_data1_large_cleanup_audit_v1/current_dependencies/CURRENT_MANIFEST_AND_ACTIVE_SOURCE.json",
        "selection_sensor_difference_audit":audits/"20261116_ahi_matched_audit/matched_input/FLOW_INPUT_DIFFERENCE_AUDIT.json",
        "shhs_plan_builder":history/"round247/prepare_private_shhs_plan.py","shhs_plan_receipt":history/"round247/private_shhs_plan_receipt.json",
        "shhs_reference_scope":history/"round247/uniqueness_scope_agent.json","shhs_runner":history/"round250/shhs_dedup_extension_phase10_mem_v3.py",
        "shhs_launch":history/"round252/memory_screen_launch.actual.json","shhs_comparison_receipt":cat/"round058/receipts/shhs_main.json",
        "supplemental_shhs_plan":history/"round253_validation/full541_coverage_manifest.candidate.private.json",
        "query_record_receipts":cat/"round058/records.jsonl","overall_reference_coverage":cat/"round058/coverage.json",
    }
    h={k:sha(p) for k,p in paths.items()}
    j={k:read(v) for k,v in paths.items() if v.suffix==".json"}
    rel=j["model_release"];cfg=j["model_config"];evaluation=j["evaluation_identity"];identity=evaluation["models"]["respiratory"]
    assert identity["checkpoint_sha256"]==h["respiratory_checkpoint"] and identity["decoder_sha256"]==h["respiratory_decoder"]
    assert h["model_release"]==identity["identity"]["root_source_release_sha256"]
    assert rel["files"]["timebase_window_current_v1/data.py"]==h["input_reader"] and rel["files"]["timebase_window_current_v1/prepare.py"]==h["input_preparation"]
    full=j["training_pool_audit"]["models"]["full_s42"];manifest=identity["identity"]["data_manifest_sha256"]
    assert full["identity"]==identity["identity"] and manifest==evaluation["manifest_sha256"]==j["training_pool_audit"]["manifest_sha256"]
    pop=j["population_equality_audit"];actual=next(x for x in pop["models"] if x["model"]=="timebase" and x["task"]=="respiratory")
    assert actual["identity"]==full["identity"] and actual["source_sha256"]==full["training_pool_sha256"]
    admission=j["data_admission"];source=j["fitted_source_binding"];audit=j["label_input_audit"]
    assert admission["manifest_sha256"]==manifest and admission["source_binding_sha256"]==h["fitted_source_binding"] and admission["audit_sha256"]==h["label_input_audit"]
    bound={}
    for role,record in admission["populations"].items():
        assert record["records"]==j["training_pool_audit"]["ready_records"][role]
        assert record["people"]==actual["roles"][role]["people"] and record["canonical_people_sha256"]==actual["roles"][role]["identity_set_sha256"]
        bound[role]={"records":record["records"],"people":record["people"],"people_digest":record["canonical_people_sha256"]}
    assert audit["TRAIN_waveform_parity_records"]==bound["train"]["records"]==6173 and audit["TRAIN_flow_overlay_parity_records"]==472
    assert admission["actual_train_windows"]==full["windows"]==actual["windows"]
    pins=source["pins"];parent=cfg["parent_manifest_path"];assert pins[parent]==cfg["parent_manifest_sha256"]
    manifests={m["path"]:m for m in j["model_manifest_inspection"]["manifests"]}
    assert manifests[parent]["sha256"]==pins[parent]
    assert j["shhs_reference_scope"]["current_SHHS_manifest"]["path"]==parent
    counts=j["shhs_plan_receipt"]["coverage"];runner=j["shhs_launch"]; rr=j["shhs_comparison_receipt"]
    assert counts["bound_SHHS32Hz_records"]==8080==j["shhs_reference_scope"]["current_SHHS_manifest"]["unique_keys"]
    assert h["shhs_runner"]==runner["new_script_sha256"] and runner["new_run_id"]==rr["run_id"]
    argv=runner["argv"];plan_sha=argv[argv.index("--plan-sha256")+1]
    assert plan_sha==j["shhs_plan_receipt"]["plan_sha256"]
    assert j["overall_reference_coverage"]["scopes"]["shhs_main"]["receipt_sha256"]==h["shhs_comparison_receipt"]
    batches={r["batch"]:r for r in rr["batches"]}
    rows=[json.loads(v) for v in paths["query_record_receipts"].read_text(encoding="utf-8").splitlines()]
    for r in rows:
        batch=r["template_batch_by_scope"]["shhs_main"]
        if batch is not None:
            b=batches[batch];assert r["query_ordinal"]//64==batch and b["complete_result_records"]==8080 and b["candidate_peak_entries"]==0 and b["strong_candidate_peak_entries"]==0
    covered=[r for r in rows if r["template_batch_by_scope"]["shhs_main"] is not None]
    shared=[r for r in covered if all(v is not None for v in r["template_batch_by_scope"].values())]
    assert len(rows)==1108 and len(covered)==sum(b["query_records"] for b in batches.values())==896 and len(shared)==128
    extra=j["supplemental_shhs_plan"];assert extra["original_path_aliases"]==counts["raw_without_bound_HDF"]==364 and extra["required_total_views"]==541
    val=j["selection_sensor_difference_audit"]
    assert val["records"]==val["counts"]["different_records"]==72 and len(val["details"])==72 and val["sampled_windows"]==val["counts"]["different_sample_windows"]==216
    return dict(frozen_release=rel["payload_sha256"],model_manifest_sha256=manifest,parent_manifest_sha256=pins[parent],
        train_pool_sha256=full["training_pool_sha256"],fitted_and_validation_sets=bound,
        fitting_windows=full["windows"],fitting_nights_with_flow_replacement=audit["TRAIN_flow_overlay_parity_records"],
        fitting_nights_without_flow_replacement_flag=bound["train"]["records"]-audit["TRAIN_flow_overlay_parity_records"],
        parent_shhs_registered_hdf_views=8080,additional_shhs_views=541,additional_views_come_from_outside_primary_hdf_record_keys=364,
        archived_validation_only_comparison=dict(nights=72,changed_input_windows=216,windows_checked=216),
        completed_primary_shhs_template_candidate_nights=len(covered),primary_shhs_template_candidate_nights_missing=len(rows)-len(covered),
        nights_also_receipted_for_MESA_MrOS_and_SHHS_extra=len(shared),archived_primary_method_single_lead_candidates=0,
        complete_training_overlay_specific_native_rescreens_run_now=0,new_strict_nights=0,
        original_evidence_sha256=h)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("public_checkout",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();a.output.write_text(json.dumps(run(a.workspace,a.public_checkout),ensure_ascii=False,indent=2)+"\n",encoding="utf8")

"""Fix the nonpilot denominator and preprocessing choices before evaluating the extension."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    for key in ["dataset","pilot-protocol","output"]:
        arg.add_argument("--"+key,type=Path,required=True)
    a=arg.parse_args(); root=a.dataset
    cat=root/"catalog/records_isleeps_combined.jsonl"
    registry=root/"experiment_ready/registry.jsonl"
    source_events=root/"experiment_ready/evidence/source_events.jsonl"
    other_gate=root/"experiment_ready/evidence/mesa_mros_duplicate_screen.json"
    with cat.open(encoding="utf8") as f:all_rows={r["record_id"]:r for r in map(json.loads,f)}
    with registry.open(encoding="utf8") as f:admitted={r["record_id"]:r for r in map(json.loads,f) if r["dataset_id"]=="isleeps_combined"}
    old=load(a.pilot_protocol)["record_ids"]
    assert set(all_rows)=={f"SN{i}" for i in range(1,101)} and len(set(old))==5
    other={r["record_id"]:r for r in load(other_gate)["per_new_record"] if r["dataset_id"]=="isleeps_combined"}
    records=[]
    for rid in sorted(all_rows.keys()-set(old),key=lambda x:int(x[2:])):
        r=all_rows[rid]; reg=admitted.get(rid,{})
        records.append(dict(record_id=rid,publisher_EDF_SHA256=r["source_edf_sha256"],
            publisher_XLSX_SHA256=r["source_xlsx_sha256"],public_file_urls=r["source_urls"],
            original_native_thermal_adapter_status=r["experiment_ready"],original_adapter_issues=r["admission_issues"],
            source_technical_registry_present=bool(reg),source_registered_signal_SHA256=reg.get("signal_npz_sha256"),
            source_registered_plan_SHA256=reg.get("plan_sha256"),MESA_MrOS_record_gate=other[rid]["admission"],
            canonical_id=other[rid]["canonical_record_id"]))
    assert len(records)==95
    artifact=dict(schema="isleeps_full_nonpilot_extension_v1",population="All remaining 95 release IDs from the complete NIMHANS 100-night public collection; historical five fixed nights analyzed separately.",
        registration_stage="Fixed before any nonpilot model scoring; no ranked or sampled ID selection.",
        pilot_ids=old,pilot_protocol_sha256=sha(a.pilot_protocol),public_source_descriptor="https://doi.org/10.1038/s41597-026-06747-w",
        catalog_sha256=sha(cat),native_registry_sha256=sha(registry),audited_native_events_sha256=sha(source_events),
        mesa_mros_waveform_gate_sha256=sha(other_gate),model_checkpoint_sha256=load(a.pilot_protocol)["checkpoint_sha256"],
        threshold=load(a.pilot_protocol)["threshold"],seed=42,
        screening="Keep every listed ID and reason. Original raw EDF/XLSX, measured Pressure Flow and Flow Th, same-clock oximetry and separate thoracic and abdominal effort, native supervised reader/hash and canonical MESA/MrOS no-match required. No guessed sensor mappings or label clock. Require the prior SHHS protocol to separately release the source record against the 6173 fitted nights and 122 additional visits before inference. Preserve supervised zero-positive nights, channel outages and zero common-window nights in their respective denominators.",
        pairing="Original flow-specific sample rates, 32 Hz model input, 80 s context, common 10 s center, 10 s stride, 900 s edge trim. Same workbook labels and unchanged companion values on compared centers. Preserve each view's own eligible windows and all four prescribed source-adapter measurements.",
        scope="Descriptive external paired-sensor experiment. Do not change training-ready status. Report coverage <70%, [70%,80%) and >=80% descriptively using thermal baseline. Evaluate on the same local GPU within the comparison; present counts, positive F1, recall, precision and AP, plus per-night values and positive contributions. The selected pilot five are excluded from this denominator.",
        records=records)
    raw=(json.dumps(artifact,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf8")
    if a.output.exists() and a.output.read_bytes()!=raw:raise ValueError("fixed roster already exists with other bytes")
    a.output.write_bytes(raw)
    print(len(records),sha(a.output))


if __name__=="__main__":
    main()

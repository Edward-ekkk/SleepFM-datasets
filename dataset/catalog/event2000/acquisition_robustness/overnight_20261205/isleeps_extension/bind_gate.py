"""Bind native upstream overlap-scanner receipts to the locked 95-record EDF and window-plan identities."""
import argparse
from pathlib import Path

from prepare_extension import check,jsonread,sha,save


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["roster","native","input","output"]:
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args(); receipt=jsonread(a.input); fixed=jsonread(a.roster); native=jsonread(a.native)
    observed={r["record_id"]:r for r in native["records"]}
    candidates={r["record_id"]:r for r in fixed["records"]}
    check(sha(a.roster)==native["fixed_roster_sha256"] and len(candidates)==95,"prespecified roster")
    historic_hash="5e1a3f7d1cd902fd576033b3fe66408bfda54220615960af4588dfbd4e4493e9"
    historical=sha(a.input)==historic_hash
    schema=receipt.get("schema")
    train="84a0010ee7bf16fcb3ddeb01d429efb641d245db222038991b46c55add80f9c8"
    check(receipt["evidence"],"missing independent gate receipts")
    if historical:
        check(receipt["manifest_sha256"]==train and len(receipt["records"])==30,"historical gate identity")
        state="PARTIAL"
    else:
        check(schema=="isleeps_existing95_training_waveform_gate_v1" and receipt["inputs"]["manifest_sha256"]==train and
            receipt["inputs"]["roster_sha256"]==sha(a.roster) and set(candidates)=={r["record_id"] for r in receipt["records"]}
            and len(receipt["records"])==95 and receipt["status"] in ["IN_PROGRESS","COMPLETE"],"independent scanner identity")
        state="COMPLETE" if receipt["status"]=="COMPLETE" else "PARTIAL"
    entries=[]
    for row in receipt["records"]:
        rid=row["record_id"]; n=observed[rid]; r=candidates[rid]
        if not historical:
            check(row["source_edf_sha256"]==r["publisher_EDF_SHA256"]==n["EDF_sha256"],"original registration "+rid)
            if not row["release_for_frozen_inference"]:
                entries.append({"record_id":rid,"record_key":row["record_key"],"release_for_frozen_inference":False,
                    "terminal_hold":row["status"].startswith("HOLD"),"status":row["status"],"hold_reason":row.get("reason")})
                continue
        check(row["record_key"]=="isleeps_combined:"+rid and row["release_for_frozen_inference"] is True and
            row["source_signal_sha256"]==r["source_registered_signal_SHA256"]==n["registered_thermal_signal_sha256"]==row["input_npz_sha256"] and
            row["plan_sha256"]==r["source_registered_plan_SHA256"]==n["registered_thermal_plan_sha256"] and n["status"]=="source_verified" and
            row["fitted_nights_screened"]==6173 and row["additional_visits_of_training_people_screened"]==122 and
            row["fitted_and_extra_unresolved_waveform_alerts"]==0 and row["positive_control_recovered_distinct_starts"]>=1 and
            (row["evidence_origin"]=="verified_historical_1108" if historical else row["status"]=="RELEASED"),"record not independently released "+rid)
        entries.append({**row,"related_unfitted_visits_checked":row["additional_visits_of_training_people_screened"]})
    check(len(set(e["record_id"] for e in entries))==len(entries),"duplicate patient gate entry")
    save(a.output,{"status":state,"fixed_roster_sha256":sha(a.roster),"source_gate_sha256":sha(a.input),
        "source_gate_file":a.input.name,"native_summary_sha256":sha(a.native),"records":entries})
    print(len(entries),sha(a.output))


if __name__=="__main__":
    main()

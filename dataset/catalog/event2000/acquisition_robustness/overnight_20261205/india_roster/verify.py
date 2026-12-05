"""Reconcile all public roster counts with the frozen scores, native gate and coverage files."""
from hashlib import sha256
import json
from pathlib import Path
from math import isclose

HERE=Path(__file__).resolve().parent
EXT=HERE.parent/"isleeps_extension"


def read(path):
    return json.loads(path.read_bytes())


def main():
    report=read(HERE/"results.json")
    def bind(path, pin):
        assert sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==pin
    bind(EXT/"fixed95.json",report["fixed_roster_sha256"])
    bind(EXT/"deployment_coverage.json",report["deployment_coverage_sha256"])
    bind(HERE/"protocol.json",report["protocol_sha256"])
    roster=read(EXT/"fixed95.json")["records"]
    old=read(EXT/"deployment_coverage.json")
    native=read(EXT/"source/native_summary.json")
    frozen=read(EXT/"results.json")
    bind(EXT/"results.json",old["results_sha256"])
    bind(EXT/"source/native_summary.json",old["source_sha256"])
    records={r["record_id"]:r for r in report["records"]}
    evidence={r["record_id"]:r for r in native["records"]}
    assert len(records)==len(roster)==95 and len(set(x["canonical_id"] for x in roster))==94
    for x in roster:
        rid=x["record_id"]
        r=records[rid]
        assert (r["original_edf_sha256"],r["original_workbook_sha256"],r["canonical_id"])==(x["publisher_EDF_SHA256"],x["publisher_XLSX_SHA256"],x["canonical_id"])
        assert 0<=r["emitted_positive"]<=r["positive"]<=r["known"] and r["known"]+r["unknown"]==r["geometric"]
        if r["status"]=="scored":
            assert evidence[rid]["status"]=="source_verified"
        else:
            assert evidence[rid]["status"]=="held" and r["emitted_known"]==0 and sum(r["detected"].values())==0
    for x in frozen["records"]:
        if x["status"]=="scored":
            r=records[x["record_id"]]
            assert r["status"]=="scored" and x["positive"]==r["emitted_positive"]
            for k in ("pressure","thermal"):
                assert x["metrics"][k]["tp"]==r["detected"][k]
    for x in old["records"]:
        r=records[x["record_id"]]
        assert (r["known"],r["positive"])==(x["all_known"],x["all_positive"])
    canon=[r for r in records.values() if r["canonical_id"]==r["record_id"]]
    def check(group,s):
        assert len(group)==s["nights"]
        for k in ("geometric","known","unknown","positive","emitted_known","emitted_positive"):
            assert sum(v[k] for v in group)==s[k]
        for k in ("pressure","thermal"):
            tp=sum(v["detected"][k] for v in group)
            assert tp==s[k]["tp"] and isclose(tp/s["positive"],s[k]["detected_over_all_known_positive"])
            if s["emitted_positive"]:
                assert isclose(tp/s["emitted_positive"],s[k]["recall_on_emitted_positive"])
            else:
                assert s[k]["recall_on_emitted_positive"] is None
    check(canon,report["all_canonical"])
    check([r for r in canon if r["status"]!="scored"],report["unique_held"])
    check([r for r in canon if r["record_id"]!="SN1"],report["without_all_constant"])
    for k,v in report["by_status"].items():
        check([r for r in canon if r["status"]==k],v)
    alias=records["SN28"]
    canonical=records[alias["canonical_id"]]
    assert all(alias[k]==canonical[k] for k in ("target_grid_sha256","stage_grid_sha256","event_intervals_sha256","duration_seconds"))
    assert report["duplicate_equal_digital_channels"]==28 and canonical["record_id"]=="SN15"
    assert alias["event_rows_with_attached_stage"]==0 and canonical["event_rows_with_attached_stage"]==28
    assert records["SN2"]["oximetry_source"]["reported_period_seconds"]==30
    receipt=dict(status="PASS",source_release_ids=len(roster),canonical_nights=len(canon),frozen_scored_nights=len(old["records"]),
                 unique_held_nights=report["unique_held"]["nights"],duplicate_ids=1,
                 all_canonical_positive=report["all_canonical"]["positive"],verified_prior_native_denominators=len(old["records"]),
                 new_original_records=0,existing_record_repairs=0,new_training_admissions=0)
    (HERE/"verification.json").write_bytes((json.dumps(receipt,indent=2)+"\n").encode())
    print(receipt)


if __name__=="__main__":
    main()

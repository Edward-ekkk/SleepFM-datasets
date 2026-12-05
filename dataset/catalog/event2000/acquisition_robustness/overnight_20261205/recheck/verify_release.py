"""Verify the public scope, controls, cohort counts and alarm reconciliation; no original waveforms needed."""
import argparse
import hashlib
import json
from pathlib import Path

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root):
    full=read(root/"full_reconciliation.json")
    ctrl=read(root.parent/"gate/masked_controls.json")
    train=read(root/"shhs_screen.json");linked=read(root/"linked_screen.json")
    comp=read(root/"comparator_reconciliation.json")
    assert full["receipt_reconciliation"]=="COMPLETE" and (full["fitted_nights"],full["fitted_source_people"],full["canonical_related_visits"])==(6173,4316,122)
    assert len(full["query_order"])==5 and all(row["same_source_templates"]==6 and not row["different_source_false_repeated"] for row in ctrl["real_masked_identity"])
    assert [r["record_key"] for r in ctrl["real_masked_identity"]]==full["query_order"]
    assert all(row["recovered_exact_injected_offset_templates"]==6 for row in ctrl["affine_shift_masked_recovery"])
    assert ctrl["independently_distinct_off_diagonal_nights"]==20 and ctrl["single_copied_thorax_two_lead"]==0
    assert sha(root/"shhs_screen.json")==full["scopes"]["shhs"]["screen_summary_sha256"]
    assert sha(root/"linked_screen.json")==full["scopes"]["linked"]["screen_summary_sha256"]
    assert train["reference_roles"]=={"fitted":6173,"additional":4} and linked["reference_roles"]=={"related":161}
    assert comp["summary"]["reference_roles"]=={"mesa":1874,"mros1":2738,"mros2":930}
    counts={}
    for tag,s,r in [("shhs",train,full["scopes"]["shhs"]),("linked",linked,full["scopes"]["linked"]),("mesa_mros",comp["summary"],comp["reconciliation"])]:
        assert s["scope"]==r["scope"]==tag and s["errors_by_role"]=={}
        assert s["resolved_reference_views"]==sum(s["reference_roles"].values())==r["actual_numeric_views"]
        assert s["controls_sha256"]==sha(root.parent/"gate/masked_controls.json") and s["template_set_sha256"]==ctrl["template_set_sha256"]
        assert s["receipt_aggregate_sha256"]==r["source_receipts_sha256"]
        assert full["query_order"]==[v["record_key"] for v in s["records"]]
        for j,d in enumerate(s["records"]):
            for term in ["single_review","coarse","two_lead_gt995","noncomparable"]:
                assert d[term]==sum(gr["per_query"][j][term] for gr in r["groups"].values())
            assert d["single_review"]==sum(g.get(str(j),{}).get("alarms",0) for g in r["raw_alarm_replay_by_role_and_query_index"].values())
            assert d["two_lead_gt995"]==d["noncomparable"]==d["refs_with_repeated_strong_same_lag"]==d["refs_without_any_finite_80s_thor_envelope"]==0
        alarms=[i for g in r["raw_alarm_replay_by_role_and_query_index"].values() for i in g.values()]
        assert all(i["two_templates_within_one_second_lag"]==0 and i["two_leads_at_least_0_90"]==0 for i in alarms)
        counts[tag]={"reference_views":s["resolved_reference_views"],"single_lead_alarms_replayed":sum(i["alarms"] for i in alarms),
                     "highest_other_lead_at_any_alert_shift":max(i["max_second_any_weak_shift"] for i in alarms)}
    assert counts["shhs"]["single_lead_alarms_replayed"]+counts["linked"]["single_lead_alarms_replayed"]==2436
    return counts

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("result_directory",type=Path,nargs="?",default=Path(__file__).resolve().parent)
    print(json.dumps(verify(p.parse_args().result_directory),indent=2))

"""Bind the signed-off round-276 single-channel review to the same rehashed input and receipts."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def select(rows, key):
    result = [row for row in rows if row["record_key"] == key]
    if len(result) != 1:
        raise ValueError(f"Missing or duplicate record for {key}")
    return result[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("raw-gate", "templates", "prior-review", "prior-public", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    a = parser.parse_args()
    gate, templates, prior, published = map(read, (a.raw_gate, a.templates, a.prior_review, a.prior_public))
    assert sha(a.prior_public) == "47a417c007bbbb0a996fc48833ae2de0368578d782d7a28044cae464c57a5c2e"
    assert sha(a.prior_review) == published["applied_receipt_sha256"]
    assert gate["formal_template_bindings_sha256"] == sha(a.templates)
    assert gate["inputs"]["manifest_sha256"] == published["frozen_training_manifest_sha256"] == prior["inputs"]["manifest_sha256"]
    assert prior["receipt_reconciliation"]["all_raw_peak_alerts_matched_to_manual_review"] and prior["receipt_reconciliation"]["unadjudicated_candidate_pairs"] == 0
    assert published["unresolved_pairs"] == 0 and published["native_review_peaks"] == 22
    evidence = next(group for group in gate["evidence"] if group["name"] == "historical")
    leaves = {g["scope"]: g for g in evidence["subproofs"] if g["run"] == "round276"}
    assert leaves["private_results"]["selected_receipts_sha256"] == prior["private_reference_results_digest"]
    assert leaves["extra_visits/private_results"]["selected_receipts_sha256"] == prior["additional_related_visit_review"]["protected_evidence_digest"]
    key = "OSASUD:patient_22"
    row = select(gate["records"], key)
    decision = select(prior["candidate_review"], key)
    assert decision["clear"] and decision["decision"] == "REVIEW_CLOSED_SINGLE_THORACIC_5HZ_PERIODICITY"
    signals = select(prior["reader_parity"]["records"], key)
    proof = select(templates["fresh"]["historical_round276"]["public_records"], key)
    original = select(prior["records"], key)
    extra = select(prior["additional_related_visit_review"]["records"], key)
    assert signals["valid_waveform_matches"] and signals["all_different_samples_by_lead"] == [0, 0, 0, 0]
    assert proof["input_waveform_sha256"] == row["native_cache_sha256"] == signals["screen_input_sha256"]
    assert proof["input_model_sha256"] == row["source_signal_sha256"] == signals["source_signal_sha256"] == original["source_signal_sha256"]
    assert original["release_for_frozen_inference"] and original["strong_hits"] == 0
    assert original["fitted_nights_screened"] == row["fitted_nights_screened"] == 6173
    assert original["related_unfitted_visits_checked"] == row["additional_visits_of_training_people_screened"] == 122
    assert extra["strong_hits"] == extra["review_hits"] == 0
    assert original["review_hits"] == row["fitted_and_extra_unresolved_waveform_alerts"] == sum(g["all_peaks"] for g in decision["groups"]) == 22
    assert all(g["max_second_lead_same_lag"] < 0.035 for g in decision["groups"])
    assert row["status"] == "HOLD_NATIVE_ALERT" and row["evidence_origin"] == "verified_historical_17"
    template_components = [proof[n] for n in ("starts_and_kinds_sha256", "coarse_templates_sha256", "native_templates_sha256")]
    row.update(formal_template_identity_sha256=hashlib.sha256(json.dumps(template_components, separators=(",", ":")).encode()).hexdigest(),
               fitted_and_extra_unresolved_waveform_alerts=0, raw_single_lead_review_alerts=22,
               adjudication=decision["decision"], status="RELEASED", release_for_frozen_inference=True)
    gate["record_status_counts"] = dict(Counter(r["status"] for r in gate["records"]))
    gate["released_nights"] = sum(r["release_for_frozen_inference"] for r in gate["records"])
    assert gate["released_nights"] == len(gate["records"]) == 30
    gate["historical_adjudication_binding"] = dict(raw_gate_sha256=sha(a.raw_gate),
        prior_published_sha256=sha(a.prior_public), prior_review_sha256=sha(a.prior_review),
        procedure_sha256=sha(Path(__file__)), raw_single_lead_peaks=22, strong_two_lead_hits=0, pending=0)
    a.output.write_bytes((json.dumps(gate, indent=2, allow_nan=False) + "\n").encode())
    print(gate["record_status_counts"])


if __name__ == "__main__":
    main()

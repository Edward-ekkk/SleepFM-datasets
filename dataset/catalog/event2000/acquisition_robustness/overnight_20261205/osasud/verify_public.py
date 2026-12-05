"""Reproduce the coverage, confusion counts and sensitivities from the published 30 record summaries."""
import hashlib
import json
from pathlib import Path


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def main():
    base = Path(__file__).resolve().parent
    gate = json.loads((base / "adjudicated_gate.json").read_bytes())
    result = json.loads((base / "results.json").read_bytes())
    for field, name in (("gate_snapshot_sha256", "adjudicated_gate.json"), ("source_30_sha256", "source_30.json"), ("protocol_sha256", "fixed_protocol.json")):
        assert result[field] == sha(base / name)
    rows = result["records"]
    assert result["status"] == "COMPLETE" and len({r["record_key"] for r in rows}) == len(rows) == 30
    grants = {r["record_key"]: r for r in gate["records"]}
    source = {r["record_key"]: r for r in json.loads((base / "source_30.json").read_bytes())["records"]}
    assert set(grants) == set(source) == {r["record_key"] for r in rows}
    for row in rows:
        ref = source[row["record_key"]]
        release = grants[row["record_key"]]
        assert release["release_for_frozen_inference"] and release["fitted_and_extra_unresolved_waveform_alerts"] == 0
        assert row["source_signal_sha256"] == ref["source_signal_sha256"] == release["source_signal_sha256"]
        assert row["input_evidence"]["formal_template_identity_sha256"] == release["formal_template_identity_sha256"]
        assert row["tp"] + row["fn"] == ref["four_channel_predictable_positive_centers"]
        assert row["tp"] + row["fn"] + ref["known_positives_lost_missing_oxygen_context"] == ref["all_known_positive_centers"]
        assert sum(row[k] for k in ("tn", "fp", "fn", "tp")) == ref["four_channel_predictable_windows"]
    totals = result["aggregate_scored_records"]
    for key in ("tp", "fp", "tn", "fn", "known_center_windows", "all_known_positive_centers", "four_channel_predictable_windows",
                "four_channel_predictable_positive_centers", "known_positives_lost_missing_oxygen_context"):
        assert totals[key] == sum(r[key] for r in rows)
    tp, observed, positive = (totals[k] for k in ("tp", "four_channel_predictable_positive_centers", "all_known_positive_centers"))
    assert totals["known_positive_observability"] == observed / positive
    assert totals["recall_among_observable_positives"] == tp / observed
    assert totals["effective_detection_of_all_known_positives"] == tp / positive
    print(json.dumps({"nights": len(rows), "observed_positive": observed, "all_positive": positive, "detected": tp,
                      "conditional_recall": tp / observed, "overall_detection": tp / positive}, indent=2))


if __name__ == "__main__":
    main()

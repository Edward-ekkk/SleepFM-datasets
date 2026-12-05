"""Reconcile common-positive window counts with three published frozen evaluations."""
import argparse
import hashlib
import json
from pathlib import Path


FAMILIES = ("apnea_only", "hypopnea_only", "both", "cross_family_adjacent")
MEASURES = ("positive_windows", "pressure_tp", "thermal_tp")


def summarize(label, roster, scored, counts, metrics):
    rows = {}
    for family, values in zip(FAMILIES, counts, strict=True):
        positive, pressure, thermal = values
        assert 0 <= pressure <= positive and 0 <= thermal <= positive
        rows[family] = dict(zip(MEASURES, values, strict=True))
        rows[family].update(
            pressure_recall=pressure / positive if positive else None,
            thermal_recall=thermal / positive if positive else None,
            recall_difference_pp=100 * (pressure - thermal) / positive if positive else None,
            net_additional_detections=pressure - thermal,
        )
    for sensor in ("pressure", "thermal"):
        assert sum(r["positive_windows"] for r in rows.values()) == metrics[sensor]["positive_windows"]
        assert sum(r[sensor + "_tp"] for r in rows.values()) == metrics[sensor]["tp"]
    return {"site": label, "roster_nights": roster, "scored_nights": scored, "families": rows}


def compare(paths):
    payloads = [p.read_bytes() for p in paths]
    spain, paired, context, athens, by_type, india = map(json.loads, payloads)
    assert spain["source_paired_result_sha256"] == hashlib.sha256(payloads[1]).hexdigest()
    assert by_type["frozen_results_sha256"] == hashlib.sha256(payloads[-1]).hexdigest()
    assert spain["checkpoint_sha256"] == paired["frozen_checkpoint_sha256"] == athens["checkpoint_sha256"] == india["model_checkpoint_sha256"]
    assert spain["threshold"] == paired["frozen_threshold"] == athens["threshold"] == india["threshold"]
    assert context["roster_sha256"] == athens["roster_sha256"] and not context["unresolved"]
    assert len(set(x["record_id"] for x in spain["records"])) == len(spain["records"]) == paired["scored_nights"]
    es = [[sum(n["groups"][f][key] for n in spain["records"])
           for key in ("known_positive", "pressure_tp", "thermal_tp")] for f in FAMILIES]
    assert context["reference_support_order"] == ["known_negative", *FAMILIES[:3], "adjacent_or_residual", "unknown"]
    calls = context["positive_model_calls_by_stage_and_reference_support_on_scored"]
    grids = [context["stage_and_reference_support_counts"]["scored"], calls["pressure"], calls["thermal"]]
    gr = [[sum(stage[i] for stage in grid) for grid in grids] for i in range(1, 5)]
    ind = [[by_type["groups"][f][key] for key in ("common_known_positive", "pressure_tp", "thermal_tp")]
           for f in FAMILIES]
    return {
        "unit": "known positive 10-second center of a common scorable 80-second input",
        "threshold": spain["threshold"], "checkpoint_sha256": spain["checkpoint_sha256"],
        "source_sha256": {label: hashlib.sha256(raw).hexdigest() for label, raw in zip(
            ("apsaa_families", "apsaa_paired", "athens_context", "athens_paired", "india_families", "india_paired"), payloads)},
        "cohorts": [
            summarize("Spain APSAA", len(paired["records"]), paired["scored_nights"], es, paired["common_window_metrics"]),
            summarize("Greece PSG-Audio", athens["roster_nights"], athens["primary_all"]["scored_nights"], gr, athens["primary_all"]["metrics"]),
            summarize("India iSLEEPS extension", india["canonical_denominator"], by_type["scored_nights"], ind, india["groups"]["all"]["pooled"]),
        ],
    }


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spain-paired", type=Path, default=here.parent.parent / "mentor_20261206/inference/paired_results.json")
    parser.add_argument("--output", type=Path, default=here / "comparison.json")
    args = parser.parse_args()
    result = compare([here / "apsaa_families.json", args.spain_paired, here.parent / "athens/final_context.json",
                      here.parent / "athens/final_matched.json", here.parent / "isleeps_extension/event_type_results.json",
                      here.parent / "isleeps_extension/results.json"])
    args.output.write_bytes((json.dumps(result, indent=2, allow_nan=False) + "\n").encode())

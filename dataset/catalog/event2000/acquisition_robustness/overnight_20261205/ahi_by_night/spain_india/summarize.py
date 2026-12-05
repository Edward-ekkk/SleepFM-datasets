"""Aggregate paired, reference-known nights; keep every reference definition distinct."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from prepare_india import HERE, DATA, RAW, REF_HASH, digest, load, roster

SENSORS=("pressure","thermal")
EVENTS={"Obstructive Apnea","Central Apnea","Mixed Apnea","Hypopnea","Central Hypopnea","Obstructive Hypopnea"}
SLEEP_STAGES={"N1","N2","N3","N4","REM"}


def grade(value):
    return int(np.searchsorted([5,15,30],value,side="right"))


def paired(rows, field, min_seconds=0):
    eligible=[r for r in rows if r[field] is not None and all(r[s]["status"]=="SUCCESS" and
              r[s]["observed_seconds"]>=min_seconds for s in SENSORS)]
    out={"paired_nights":len(eligible),"minimum_observed_10s_center_seconds_each":min_seconds}
    y=np.array([grade(r[field]) for r in eligible],dtype=int)
    hits={}
    for s in SENSORS:
        yh=np.array([r[s]["original_grade"] for r in eligible],dtype=int)
        hits[s]=yh==y
        cm=np.bincount(4*y+yh,minlength=16).reshape(4,4)
        out[s]={"correct":int(hits[s].sum()),"acc":float(hits[s].mean()) if len(y) else None,
                "median_observed_hours":float(np.median([r[s]["observed_seconds"]/3600 for r in eligible])) if len(y) else None,
                "confusion_reference_by_predicted":cm.tolist()}
    p,t=hits["pressure"],hits["thermal"]
    out["paired_correctness"]={"both_correct":int((p&t).sum()),"pressure_only":int((p&~t).sum()),
             "thermal_only":int((~p&t).sum()),"both_incorrect":int((~p&~t).sum())}
    out["different_predicted_grade"]=sum(r["pressure"]["original_grade"]!=r["thermal"]["original_grade"] for r in eligible)
    return out


def india():
    rows=load(HERE/"private/india_predictions.json")["records"]
    assert len(rows)==len(set(r["record_id"] for r in rows))==88
    items={item[0]:item for item in roster()}
    sys.path.insert(0,str(DATA/"scripts"))
    import qc_isleeps as qc
    for row in rows:
        rid=row["record_id"]
        _,native,registry,_,ref=items[rid]
        assert row["reference_ahi"]==ref
        book=RAW/(rid+".xlsx"); edf=RAW/(rid+".edf")
        assert digest(book)==(native.get("XLSX_sha256") or native["xlsx_sha256"])
        labels=qc.parse_labels(book,qc.edf_layout(edf))
        assert labels["flow_sheet_path"] and labels["stage_sheet_path"] and labels["stage_grid_max_error_seconds"]<1e-4
        assert not labels["unknown_stage_values"] and not labels["event_nonpositive_durations"] and not labels["event_rows_outside_record"]
        assert labels["stage_period_seconds"]==30
        sleep=sum(s["duration_seconds"] for s in labels["stage_rows"] if s["source_stage"] in SLEEP_STAGES)
        assert sleep>0
        ev=labels["event_rows"]
        assert all(e["event_name"] in EVENTS|{"RERA","Body event"} for e in ev)
        assert sum(e["event_name"] in EVENTS for e in ev)==native["native_positive_events"]
        count=sum(e["event_name"] in EVENTS and e["source_sleep_stage"] in SLEEP_STAGES for e in ev)
        row["worksheet_ahi"]=count*3600/sleep
        row["worksheet_tst_seconds"]=sleep
        row["worksheet_event_count"]=count
    official=[r for r in rows if r["reference_ahi"] is not None]
    augmented=HERE/"private/india_reference_audit.json"
    augmented.write_text(json.dumps(rows,allow_nan=False),encoding="utf8")
    out={"dataset":"iSLEEPS","published_ids":100,"canonical_nights":99,"source_and_overlap_released":88,"unreleased_unique":11,"duplicate_aliases":1,
         "prediction_available":{s:sum(r[s]["status"]=="SUCCESS" for r in rows) for s in SENSORS},
         "primary_reference":{"reference_type":"published AHI_1_B from Figshare subject_description.xlsx; exact EDF basename match after whitespace trim",
          "source_url":"https://ndownloader.figshare.com/files/55163861","sha256":REF_HASH,
          "publisher_rows":100,"reference_value_count":100,"direct_EDF_name_matches_entire_100":90,"no_exact_join_among_scored":len(rows)-len(official),
          "public_metadata_id_mismatch":"Ten published table identifiers are AN1 through AN10 instead of EDF names SN11 through SN20. No positional or outcome-based mapping."},
         "official_AHI":paired(rows,"reference_ahi"),"official_AHI_both_observed_4h":paired(rows,"reference_ahi",14400),
         "source_worksheet":{"method":"Count single apnea or hypopnea rows explicitly labeled N1–N4/REM in Flow Events, divided by the sum of complete, regularly spaced 30-second N1–N4/REM rows in the source Sleep profile worksheet. RERA, Body events and wake/artifact-staged respiratory events excluded. Includes entire native expert worksheet independently of signal-quality masks or model-generated sleep.",
           "available":len(rows),"official_vs_rebuilt_grade_agreement":sum(grade(r["worksheet_ahi"])==grade(r["reference_ahi"]) for r in official),"official_compared_nights":len(official),
           "all_worksheet_scored":paired(rows,"worksheet_ahi"),"worksheet_both_observed_4h":paired(rows,"worksheet_ahi",14400),
           "official_unmatched_5_only":paired([r for r in rows if r["reference_ahi"] is None],"worksheet_ahi")}}
    return out


def spain():
    data=load(HERE/"private/private_spain.json")
    rows=data["records"]
    assert len(rows)==len({r["record_id"] for r in rows})==32
    return {"dataset":"APSAA","published_and_released_nights":32,"source":"https://zenodo.org/records/14096541",
            "paper":"https://doi.org/10.1186/s13636-025-00410-9","archive_root_files":data["archive_root_files"],
            "paired_predicted":sum(all(r[s]["status"]=="SUCCESS" for s in SENSORS) for r in rows),
            "prediction_available":{s:sum(r[s]["status"]=="SUCCESS" for r in rows) for s in SENSORS},
            "independently_verified_per_night_clinical_AHI":0,"clinical_AHI_ACC":None,
            "secondary_reference":"Published-segment recording-hour event rate: count each manually labeled obstructive/central/mixed apnea or hypopnea starting within the entire shared released signal span, divided by that same span in hours (to whole seconds). The publisher omitted the first and final hour before release. The paper has no case-level clinical AHI mapping and the polygraphs lack EEG staging. Model estimates use predicted sleep time only on usable target intervals, so this secondary agreement is between indices with different denominators.",
            "out_of_span_event_onsets_excluded":sum(r["events_starting_after_trace"] for r in rows),
            "events_with_end_outside_span_but_onset_inside":sum(r["events_crossing_end"] for r in rows),
            "published_segment_event_rate_agreement":paired(rows,"reference_released_recording_event_rate"),
            "published_segment_event_rate_agreement_both_observed_4h":paired(rows,"reference_released_recording_event_rate",14400)}


if __name__=="__main__":
    for name in sys.argv[1:] or ["india","spain"]:
        result={"india":india,"spain":spain}[name]()
        (HERE/(name+"_aggregate.json")).write_text(json.dumps(result,allow_nan=False,indent=2)+"\n",encoding="utf8")

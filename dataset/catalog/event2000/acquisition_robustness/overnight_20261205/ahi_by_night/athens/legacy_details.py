"""Describe source-reference ambiguity and valid observation among the eight legacy nights."""
from collections import Counter
from pathlib import Path
import json

from run_athens import MODES, grade, load, write


def main():
    work=Path(__file__).resolve().parent/"legacy"
    rows=load(work/"records.json")
    assert len(rows)==8 and len({r["record_id"] for r in rows})==8
    assert all("error" not in r for r in rows)
    refs=[r for r in rows if r["reference"]["total_sleep_seconds"]>0]
    # Count uncertainty for historical original RMLs with machine-marked respiratory events.
    stable=[r for r in refs if len({grade(r["reference"][k]) for k in
        ("manual_ahi","sleep_onset_only_ahi","including_machine_ahi")})==1]
    paired=[r for r in stable if all(r[m]["status"]=="SUCCESS" for m in MODES)]
    result=load(work/"summary.json")
    result["model_outputs_before_reference_gate"]={m:sum(r[m]["status"]=="SUCCESS" for r in rows) for m in MODES}
    result["reasons_model_failed"]={m:Counter("+".join(r[m]["failure_reasons"]) for r in rows if r[m]["status"]!="SUCCESS") for m in MODES}
    result["uncertain_reference_grades"]=len(refs)-len(stable)
    result["machine_marked_episodes_present_nights"]=sum(r["reference"]["event_counts"].get("machine",0)>0 for r in refs)
    result["paired_stable_reference_classes"]=dict(Counter(grade(r["reference"]["manual_ahi"]) for r in paired))
    result["paired_stable_correctness"]=dict(Counter("".join("1" if r[m]["original_grade"]==grade(r["reference"]["manual_ahi"]) else "0" for m in MODES) for r in paired))
    result["both_at_least_4h"]=sum(min(r[m]["observed_seconds"] for m in MODES)>=14400 for r in paired)
    write(work/"audited_summary.json",result)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()

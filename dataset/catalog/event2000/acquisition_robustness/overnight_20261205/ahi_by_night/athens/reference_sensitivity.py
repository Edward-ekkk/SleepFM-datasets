"""Summarize reference-only checks over the full private RML export without accessing model outputs."""
from collections import Counter
from pathlib import Path
from run_athens import UNKNOWN, grade, load, write


def main():
    work=Path(__file__).resolve().parent
    results=Counter()
    for p in sorted((work/"refs").glob("*.json")):
        ref=load(p)
        grade0=grade(ref["manual_ahi"])
        counts=ref["event_counts"]
        sec=ref["total_sleep_seconds"]
        unknown=sum(ref["stage_seconds"].get(k,0) for k in UNKNOWN|{"before_first_stage"})
        results["reference_nights"]+=1
        results["unscored_time_present"]+=int(unknown>0)
        results["grade_changed_if_all_unscored_assumed_asleep"]+=int(grade(counts.get("manual",0)*3600/(sec+unknown))!=grade0)
        results["grade_changed_if_subten_second_manual_excluded"]+=int(grade((counts.get("manual",0)-counts.get("manual_under_10s",0))*3600/sec)!=grade0)
    assert results["reference_nights"]==270
    write(work/"reference_sensitivity.json",results)
    print(dict(results))


if __name__=="__main__":
    main()

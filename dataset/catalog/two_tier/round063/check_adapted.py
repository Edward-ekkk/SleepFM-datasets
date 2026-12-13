"""Audit stored MGH positive intervals against raw-proven source timings."""

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "round061"))
from inspect_event_sources import load_tables

TARGETS = {"resp_obstructiveapnea", "resp_centralapnea", "resp_mixedapnea", "resp_hypopnea"}


def compare(root, native, events):
    raw = defaultdict(Counter)
    assert len(native["records"])==994 and all(r["identical"] and not r["marker_issues"] for r in native["records"])
    for e in events:
        if e["subject_id"].startswith("CH2018_") and e["event_type_raw"] in TARGETS and e["event_class"] == "respiratory":
            t = Decimal(e["onset_sec"])
            sid = e["subject_id"].removeprefix("CH2018_")
            raw[sid][e["event_type_raw"],round(200*t),round(200*(t+Decimal(e["duration_sec"])))] += 1
    available = {}
    for path in root.glob("event2000_physionet_b*/source_intervals/PHYSIONET_2018/*.jsonl"):
        assert path.stem not in available
        available[path.stem] = path
    assert set(available) <= {r["record"] for r in native["records"]}
    results=[]
    for r in native["records"]:
        sid = r["record"]
        ref = raw[sid]
        assert sum(ref.values()) == sum(r["raw_events"].get(t,0) for t in TARGETS)
        row = {"record":sid, "original_AH_events":sum(ref.values()),"positive_interval_file_present":sid in available}
        if sid in available:
            val = Counter()
            other = Counter()
            for line in available[sid].read_bytes().splitlines():
                e = json.loads(line)
                if e["positive"]:
                    val[e["native_type"],e["onset_sample200"],e["end_sample200"]] += 1
                else:
                    other[e["native_type"]] += 1
            row.update(positive_sidecar_entries=sum(val.values()),missing=sum((ref-val).values()),
                       extra=sum((val-ref).values()),known_nonpositive_reference_types=dict(other))
        results.append(row)
    return results


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("experiment_ready",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    _,events,_,_,hashes=load_tables()
    evidence=json.loads(Path(__file__).with_name("annotation_comparison.json").read_bytes())
    assert hashes==evidence["derived_member_hashes"]
    result=compare(args.experiment_ready,evidence,events)
    args.output.write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in result),encoding="utf8")

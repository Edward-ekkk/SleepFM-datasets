"""Rebuild the source-level reconciliation from frozen public metric files.

No patient or file identifiers are emitted. This is a recheck of the previously
computed window statistics, not a new inference pass or a release of the hold.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
METRICS="8043be10884919eec535f00a2deba88999ae268c59e18305b3abd28f4b819c9a"
REGISTRY="190d41860106edb3d3a08a2908b60add218d5b148664810a6ca296280f49e476"
POLICY="30288b066c7762c49f5320ce8c63c55dc0716f2aae6bbfdca96c17e0fc8157f7"


def verified(path,digest):
    content=path.read_bytes().replace(b"\r\n",b"\n")
    if sha256(content).hexdigest()!=digest:
        raise ValueError("Input signature changed")
    return content


def stats(folder,registry):
    if not __debug__:
        raise ValueError("Enable assertions")
    rule=json.loads(verified(folder/"POLICY.json",POLICY))
    original=list(map(json.loads,verified(folder/"ALL_RECORD_METRICS.jsonl",METRICS).splitlines()))
    candidates=list(map(json.loads,verified(registry,REGISTRY).splitlines()))
    before={r["record_key"]:r for r in original}
    after={r["record_key"]:r for r in candidates}
    assert len(before)==len(original)==1475 and len(after)==len(candidates)==1108
    assert set(after)<=set(before)
    assert rule["minimum_positive_windows_per_record"]==0
    cover=json.loads((HERE.parent/"round103/coverage.json").read_bytes())
    assert cover["registry_sha256"]==REGISTRY
    for row in original+candidates:
        sw=row["signal_valid_windows"]
        n=row["supervised_windows"]
        assert n==row["positive_windows"]+row["negative_windows"]
        assert n+row["unknown_target_windows"]==sw
        assert n*rule['geometry']['target_seconds']==row["unique_supervised_target_seconds"]
        assert row["signal_window_coverage"]==sw/row["geometric_windows"]
        assert row["known_label_fraction"]==(n/sw if sw else 0)
        passed=(row["dataset_id"] not in rule["excluded_from_adult_goal_datasets"]
                and row["unique_supervised_target_seconds"]>=rule["minimum_unique_supervised_target_seconds"]
                and n>=rule["minimum_supervised_windows"]
                and row["signal_window_coverage"]>=rule["minimum_signal_window_coverage"]
                and row["known_label_fraction"]>=rule["minimum_known_label_fraction_of_signal_windows"])
        assert passed==row["quantitative_quality_pass"]
    active={k for k,v in before.items() if v["quantitative_quality_pass"]}
    changed=set(after)-active
    assert active<=set(after)
    assert all(r["quantitative_quality_pass"] for r in candidates)
    assert len(changed)==15
    csv_bytes=verified(HERE.parent/"round091/athens_by_night.csv",
                       "6eeaa15327f77e46da480dc60bc86fcaf00ba4e63e73784c8c4914de764f038f")
    pairs={r["record_id"]:r for r in csv.DictReader(csv_bytes.decode().splitlines())}
    assert len(pairs)==15 and set(pairs)=={after[k]["record_id"] for k in changed}
    different=[]
    for k,b in after.items():
        a=before[k]
        assert b["dataset_id"]==a["dataset_id"] and b["record_duration_seconds"]==a["record_duration_seconds"]
        if k in changed:
            assert b["dataset_id"]=="PSG_AUDIO" and "nasal_pressure" in a["required_domain"]
            assert "thermal" in b["required_domain"]
            tab=pairs[b["record_id"]]
            assert int(tab["pressure_known"])==a["supervised_windows"]
            assert int(tab["thermal_known"])==b["supervised_windows"]
            assert int(tab["common_label_differences"])==0
            differs=a["selected_reference"]!=b["selected_reference"]
            assert differs==(tab["label_rules_differ"]=="True")
            if differs:
                assert a["selected_reference"]=="original_RML_manual_events_all_ChannelFail_unknown_v2"
                assert b["selected_reference"]=="original_RML_manual_events_v1"
                n=int(tab["common_known"])
                usable=b["signal_valid_windows"]
                different.append(dict(thermal_signal_windows=usable,thermal_provisional_known=b["supervised_windows"],
                                      common_known=n,common_positive=int(tab["common_positive"]),
                                      conservative_known_share=n/usable,conservative_seconds=n*10,
                                      thermal_coverage=b["signal_window_coverage"],
                                      passes_if_thermal_only_labels_removed=n>=1440 and n*10>=14400 and
                                      n/usable>=.8 and b["signal_window_coverage"]>=.8))
        else:
            assert all(a[f]==b[f] for f in ("required_domain","supervised_windows","positive_windows","negative_windows"))
    assert len(different)==1
    sources={}
    for key in sorted({x["dataset_id"] for x in original}):
        src=[v for v in original if v["dataset_id"]==key]
        ids=[v["record_key"] for v in src]
        group=[after[k] for k in ids if k in after]
        passed=sum(k in active for k in ids)
        extra=sum(k in changed for k in ids)
        assert len(group)==passed+extra
        counts={k:v["by_source"].get(key,0) for k,v in cover["scopes"].items()}
        assert all(n==len(group) for n in counts.values())
        sources[key]=dict(original_rows=len(src),original_quality_pass=passed,alternative_same_key=extra,
                          selected=len(group),not_selected=len(src)-len(group),old_receipted=counts,
                          minimum_selected_seconds=min((u["unique_supervised_target_seconds"] for u in group),default=None),
                          selected_seconds=sum(u["unique_supervised_target_seconds"] for u in group),
                          supervised_windows=sum(u["supervised_windows"] for u in group),
                          positive_windows=sum(u["positive_windows"] for u in group),
                          negative_windows=sum(u["negative_windows"] for u in group),
                          zero_positive_records=sum(u["positive_windows"]==0 for u in group),
                          unknown_windows=sum(u["unknown_target_windows"] for u in group),
                          domains=dict(Counter(u["required_domain"] for u in group)),
                          reasons_among_not_selected=dict(Counter(label for u in src if u['record_key'] not in after
                                                                 for label in u['rejection_reasons'])),
                          newly_admitted=0)
    totals={k:sum(v[k] for v in sources.values()) for k in ("original_rows","original_quality_pass","alternative_same_key",
             "selected","not_selected","selected_seconds","supervised_windows","positive_windows",
             "negative_windows","zero_positive_records","unknown_windows","newly_admitted")}
    return dict(policy_sha256=POLICY,registry_sha256=REGISTRY,metrics_sha256=METRICS,
                sources=sources,totals=totals,alternative_label_sensitivity=different[0],final_hold_released=False)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--folder",type=Path,default=HERE.parents[2]/"experiment_ready/training_ready_v2")
    args=ap.parse_args()
    print(json.dumps(stats(args.folder,args.folder/"registry.jsonl"),indent=2))

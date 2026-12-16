"""Recompute all 1,108 review states with both signs, without readmission."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from io import StringIO
import json
import csv

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE/name).read_bytes())


def calculate():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with (HERE.parent/"round113/progress.csv").open(encoding="utf8") as stream:
        rows=list(csv.DictReader(stream))
    reports=load("../round107/audit.json")["reports"]
    for j in range(109,114):
        for patch in load(f"../round{j}/checks.json"):
            b=str(patch["by_record"]["batch"])
            assert b not in reports
            reports[b]=patch["receipt"]
    assert len(rows)==1108 and set(map(int,reports))==set(range(18))
    probes=load("polarity.json")
    assert [p["batch"] for p in probes]==list(range(18))
    agreement=load("agreement.json")
    negative,extra=Counter(),Counter()
    groups={}
    for batch in probes:
        j=batch["batch"]
        report=reports[str(j)]
        assert batch["verified_so_far"]==(122 if j==0 else 1630) and batch["completed"]
        assert batch["prior_chain"]==report["ordered_verified_result_sha256"]
        if j:
            serial=agreement[str(j)]["official"]
            assert serial["batch"]==j and serial["verified"]==1630
            assert serial["source_chain"]==batch["prior_chain"]
            assert serial["recheck_chain"]==batch["result_digest"]
            assert serial["counts"]==batch["counts"]
        tallies=batch["counts"]
        assert tallies["lags"]==sum(report["alternate_native_shift_outcomes"].values())
        assert tallies["windows"]==report["coarse_and_pair_scope_counts"]["alternate_window_count"]
        assert tallies.get("unresolved",0)==sum(v for k,v in report["alternate_native_shift_outcomes"].items()if k.startswith("UNRESOLVED"))
        assert tallies["negative_distinct_pairs"]==len(batch["details"])
        for hit in batch["details"]:
            i=hit["public_ordinal"]
            assert i//64==j and hit["query_source"]==rows[i]["dataset_id"]
            assert hit["anchors"] and all(t["confirmed"] for t in hit["anchors"])
            negative[i]+=1
            if not hit["already_flagged"]:
                extra[i]+=1
            else:
                assert int(rows[i]["other_key_alert_pairs"])>0
            groups.setdefault(j,Counter())[(i,hit["reference_source"])]+=1
    overlap=load("overlaps.json")
    found=Counter()
    positive=Counter()
    seen=Counter()
    digest=sha256((HERE/"overlap.py").read_text(encoding="utf8").encode()).hexdigest()
    for group in overlap:
        j=group["batch"]
        assert group["script_sha256"]==digest
        assert group["chain"]==reports[str(j)]["ordered_verified_result_sha256"]
        assert group["polarity"]==probes[j]["result_digest"]
        actual=Counter()
        for t in group["rows"]:
            i=t["ordinal"]
            assert i//64==j==t["group"] and t["source"]==rows[i]["dataset_id"]
            assert t["positive"]+t["negative"]>0
            positive[i]+=int(t["positive"]>0)
            if t["negative"]:
                actual[i,t["reference"]]+=1
                found[i]+=1
            seen[i]+=1
            assert t["lags_tested"]==t["query_samples"]+t["reference_samples"]-1
            assert [r["seconds"]for r in t["results"]]==[600,7200]
            for result in t["results"]:
                assert result["qualifying"]==result["two_variable"]+result["insufficient"]
                assert result["single_at_095"]==result["double_above_0995"]==0
                if result["two_variable"]:
                    assert result["max_direct_error"]<1e-5
        assert actual==groups[j]
    assert found==negative
    states=Counter()
    for i,row in enumerate(rows):
        assert i==int(row["public_ordinal"]) and int(row["audited_public_views"])==1630
        assert int(row["other_key_alert_pairs"])==positive[i]
        assert seen[i]==positive[i]+extra[i]
        if row["alternate_polarity_rechecked"]=="1":
            assert int(row["negative_pairs"])==negative[i] and int(row["incremental_pairs"])==extra[i]
        gap=int(row["other_key_insufficient_pairs"])
        state=("alert_and_gap" if seen[i] else "gap") if gap else ("alert" if seen[i] else "no_flag_in_original_pass")
        row.update(alternate_polarity_rechecked=1,negative_pairs=negative[i],incremental_pairs=extra[i],
                   union_alert_pairs=seen[i],review_state_including_completed_checks=state)
        states[state]+=1
        assert row["strict_admitted"]=="0"
    buf=StringIO()
    writer=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue(),dict(states)


if __name__=="__main__":
    actual,counts=calculate()
    assert actual==(HERE/"progress.csv").read_text(encoding="utf8")
    print(counts)

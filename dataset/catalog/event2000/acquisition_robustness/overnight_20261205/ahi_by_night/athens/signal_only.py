"""Run the five extra V3 signal-only records without treating an absent label as zero AHI."""
from collections import Counter
from pathlib import Path
import json
import sys

import numpy as np
from run_athens import load, sha, write


def main():
    base = Path("/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130")
    work = base/"ahi_external_20261205/athens"
    dataset = base/"staging/dataset"
    sys.path.insert(0,str(base/"reference_code/dataset"))
    sys.path.insert(0,str(work.parent))
    from experiment_ready.common import strict_starts
    from frozen_night import FrozenNight
    model = FrozenNight()
    results = []
    for row in load(base/"overnight_20261205_0420/athens/roster.json")["audit_only"]:
        rid = row["record_id"]
        folder = dataset/"experiment_ready"/row["batch"]
        reg, = (r for r in map(json.loads,(folder/"inference_registry.jsonl").read_bytes().splitlines()) if r["record_id"]==rid)
        meta, = (r for r in map(json.loads,(folder/"native_source_validation.jsonl").read_bytes().splitlines()) if r["record_id"]==rid)
        assert meta["native_positive_events"]==0 and meta["source_files"]==reg["source_files"]
        signal,plan = dataset/reg["signal_path"],dataset/reg["plan_path"]
        assert sha(signal)==reg["signal_sha256"] and sha(plan)==reg["plan_sha256"]
        with np.load(signal,allow_pickle=False) as z:
            x,valid=z["x"],z["signal_valid_1s"]
        starts,_=strict_starts(valid,x)
        with np.load(plan,allow_pickle=False) as z:
            assert np.array_equal(starts,z["input_starts_seconds"])
        pred=model.score(x,starts,reg["duration_seconds"])
        results.append(dict(view=reg["flow_modality"],record_id=rid,**pred))
    assert len(results)==5
    write(work/"signal_only_private.json",results)
    summary=dict(registered=5, reference_eligible=0, independent_gate_release_270=0,
        reason="The publisher’s original RML contains zero records established as human scored apnea/hypopnea on these five. Manual-negative respiratory coverage and a same-night official AHI are unverified; do not assign zero AHI.",
        model_outputs=Counter(v["view"]+"_"+v["status"] for v in results),
        failures=Counter("+".join(v["failure_reasons"]) for v in results if v["status"]!="SUCCESS"))
    write(work/"signal_only_summary.json",summary)
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()

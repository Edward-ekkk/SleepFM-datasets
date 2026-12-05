"""Reconstruct formal per-sensor eligibility from original per-channel validity arrays, without waveforms or new predictions."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from evaluate_views import MODES, get_native, load, logical, require, sha


def count(quality, center_quality, selected):
    q=quality[:,selected]
    center=center_quality[:,selected]
    flow=q[0]
    companions=np.all(q[1:],axis=0)
    return {"selected":int(selected.sum()),"all_valid":int((flow&companions).sum()),
            "only_flow_excludes":int((~flow&companions).sum()),"only_companions_exclude":int((flow&~companions).sum()),
            "both_flow_and_companions_exclude":int((~flow&~companions).sum()),
            "flow_valid_center10_but_invalid_outer_80s":int((center[0]&~flow).sum()),
            "all_four_valid_center10_but_invalid_outer_80s":int((np.all(center,axis=0)&~(flow&companions)).sum()),
            "oxic_context_invalid_including_overlaps":int((~q[1]).sum()),
            "thoracic_context_invalid_including_overlaps":int((~q[2]).sum()),
            "abdominal_context_invalid_including_overlaps":int((~q[3]).sum())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("results","roster","dataset-root","qc-root","paired","private","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--limit",type=int)
    a=p.parse_args()
    rows=load(a.results)
    ro={r["record_id"]:r for r in load(a.roster)["records"]}
    qc=sorted(a.qc_root.glob("PSG_AUDIO*"))
    regs={}
    for batch in {r["batch"] for r in ro.values()}:
        values=[json.loads(l) for l in (a.dataset_root/"experiment_ready"/batch/"registry.jsonl").read_bytes().splitlines()]
        regs.update({(batch,r["record_id"]):r for r in values})
    results=[]
    accum={scope:{m:{"nights":0,"known_positive":Counter(),"all_known":Counter()} for m in MODES}
           for scope in ("available_rebuilt","same_released_both_views")}
    for rec in rows["records"][:a.limit]:
        rid=rec["record_id"];r=ro[rid];reg=regs[r["batch"],rid]
        eligible=[m for m in MODES if rec["views"][m].get("outcome") is not None]
        if not rec.get("reference"):
            continue
        with np.load(a.private/rid/"labels.npz",allow_pickle=False) as z:
            starts,y=z["starts"],z["targets"]
        per_mode={};hashes={}
        for mode in MODES:
            e=rec["views"][mode].get("exposure")
            if not e:
                continue
            native=get_native(r,reg,mode,a.paired,qc)
            require(native is not None,"audited native source")
            folder,meta=native
            file=folder/"signal_valid32.npy"
            require(sha(file)==e["native_mask_sha256"]==meta["derived_payload_sha256"][file.name],"exact validity bytes")
            raw=np.load(file,allow_pickle=False)
            sec=raw.reshape(4,-1,32).all(axis=2)
            prefix=np.pad(np.cumsum(~sec,axis=1,dtype=np.int32),((0,0),(1,0)))
            q=prefix[:,starts+80]==prefix[:,starts]
            center=prefix[:,starts+50]==prefix[:,starts+40]
            with np.load(a.private/rid/(mode+".plan.npz"),allow_pickle=False) as z:
                require(np.array_equal(q.all(axis=0),z["valid"]),"per-channel quality must explain full native input gate")
            hashes[mode]=logical(raw[1:],"u1")
            groups={"known_positive":count(q,center,y==1),"all_known":count(q,center,y>=0)}
            require(groups["known_positive"]["all_valid"]==e["strict_known_positive"] and groups["all_known"]["all_valid"]==e["strict_known_windows"],
                    "source-normalized output eligibility")
            per_mode[mode]=groups
            for scope in ("available_rebuilt","same_released_both_views"):
                if scope=="same_released_both_views" and len(eligible)!=2:
                    continue
                out=accum[scope][mode]
                out["nights"]+=1
                for key,v in groups.items():
                    out[key].update(v)
        if len(hashes)==2:
            require(len(set(hashes.values()))==1,"all three physical companion validity masks identical across sensors")
        results.append({"record_id":rid,"person_group_id":r["person_group_id"],"both_assessed_on_training_released_night":len(eligible)==2,
                        "companion_sample_validity_mask_sha256":next(iter(hashes.values()),None),"modes":per_mode})
    out={"native_results_sha256":hashlib.sha256(a.results.read_bytes()).hexdigest(),
         "rule":"Native 32 Hz per-channel validity, all 80 s of the four input channels. Companion = SpO2, thoracic and abdominal effort. The mutually exclusive categories are all valid, flow alone excludes, companions alone exclude and both exclude. A window can fail more than one individual companion channel. No episode/device fault cause is inferred.",
         "groups":accum,"records":results}
    a.output.write_bytes((json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps({k:{m:{'nights':v['nights'],'positive':v['known_positive']} for m,v in groups.items()} for k,groups in accum.items()}))


if __name__=="__main__":
    main()

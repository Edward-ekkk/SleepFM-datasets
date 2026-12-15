"""Exact-length screen against archived public views, plus one like-length comparison.

Whole-array identity and shifted or partial matches are separate questions.
"""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import numpy as np
from collections import Counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round103"))
from read_archives import process
from read_psg import resampled_view,normalization

SOURCE="https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/ad3aed2c4639a6487837166955fc1adde6cd4dc9/dataset/experiment_ready/additional_v1/signals/PSG_IPA/SN5_SleepStages.npz"
SOURCE_SHA="df383a8d7085911c6038d5f57e86b20acbe87b25d085ba9a9bb10215c4e06daa"
REF_SHA="295bf7afd0cb25061445f53e3ab555b4e6eaf8c52e9cbbe64051afae21d04205"
PLAN_SHA="df137ef979f265c1949cc2d344e3887e1635acc5d812c6cf2c868b52e41baf7f"


def inventory(private_plan):
    data=private_plan.read_bytes()
    assert sha256(data).hexdigest()==PLAN_SHA
    refs=json.loads(data)["baselines"]
    assert len(refs)==1630 and len({r["storage_ordinal"] for r in refs})==1630
    assert all(r["channel_order"]==["Flow","SpO2","Thor","Abdo"] and
               r["fs"]==32 and r["expected_shape"][0]==4 for r in refs)
    return dict(plan_sha256=PLAN_SHA,view_count=len(refs),
                samples_per_channel=Counter(str(r["expected_shape"][1]) for r in refs))


def compare(reference,signal,valid):
    info=json.loads((HERE/"reference_sizes.json").read_bytes())
    sizes=info["samples_per_channel"]
    assert info["plan_sha256"]==PLAN_SHA and sum(sizes.values())==1630
    tests=json.loads((HERE.parent/"round103/complete.json").read_bytes())
    matches={z["clock"]["key"]:sizes.get(str(z["views"][0]["duration_seconds"]*32),0) for z in tests}
    assert sum(matches.values())==matches["O10"]==1 and len(matches)==33
    assert not any(str((r["views"][0]["duration_seconds"]-1800)*32) in sizes for r in tests)
    assert sha256(reference.read_bytes()).hexdigest()==SOURCE_SHA
    with np.load(reference,allow_pickle=False) as data:
        ref=data["x"].astype("<f4")
        one=data["signal_valid_1s"]
    ref[1]*=100
    tmp=io.BytesIO()
    np.savez_compressed(tmp,x=ref,signal_valid_1s=one)
    assert sha256(tmp.getvalue()).hexdigest()==REF_SHA
    assert ref.shape==(4,854432) and signal.shape==valid.shape==(5,854432)
    results=[]
    for k,flow in [(0,"nasal"),(4,"thermal")]:
        take=[k,1,2,3]
        arr,ok=signal[take],valid[take]
        x,_,_=normalization(arr,ok)
        x[1]*=100
        same=[]
        stats=[]
        for i in range(4):
            same.append(np.array_equal(x[i],ref[i],equal_nan=True))
            kept=np.isfinite(x[i]) & np.isfinite(ref[i])
            kept[:900*32]=False
            kept[-900*32:]=False
            stats.append(dict(samples=int(kept.sum()),pearson=float(np.corrcoef(x[i,kept],ref[i,kept])[0,1])))
        results.append(dict(view=flow,identical_channels=same,retained_zero_lag=stats))
    return dict(file=SOURCE,source_sha256=SOURCE_SHA,reference_sha256=REF_SHA,
                public_views=1630,records=33,full_length_shape_pairs=33*1630,
                equal_length_pairs=1,matched_key="O10",length_matches_after_trimming_query_only=0,
                exact_matches=sum(all(v["identical_channels"]) for v in results),
                channel_order=["Flow","SpO2","Thor","Abdo"],comparisons=results,
                shifted_matches_checked=False,training_dedup_complete=False)


def from_archive(osa,reference,reader):
    specs=json.loads((HERE.parent/"round100/ranges.json").read_bytes())
    groups=json.loads((HERE.parent/"round100/paired.json").read_bytes())["sources"]
    results=[]
    def visit(hdr,raw,ref,views):
        if ref["key"]!="O10":
            return
        x,m,_=resampled_view(hdr,raw,ref['primary_flow'])
        y,n,_=resampled_view(hdr,raw,ref['alternative_flow'])
        results.append(compare(reference,np.vstack([x,y[:1]]),np.vstack([m,n[:1]])))
    for _ in process(osa,reader,specs[1],groups[1],visit=visit):
        pass
    result,=results
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("osa",type=Path)
    ap.add_argument("reference",type=Path)
    ap.add_argument("--unrar",default="unrar")
    args=ap.parse_args()
    print(json.dumps(from_archive(args.osa,args.reference,args.unrar),allow_nan=False,indent=2))

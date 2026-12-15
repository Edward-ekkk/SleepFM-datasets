"""Positive, single-lead and missing-data controls for this screen. No subjects added."""
import argparse
import json
from pathlib import Path
import numpy as np
from screen_public import FS,WIDTH,ALGORITHM,previous,inputs,probes,compare,coarse_scan
from alternate_probes import test


def run(scratch):
    algo=previous.batch.load_algorithm(ALGORITHM)
    rows=inputs()[:2]
    templates=probes(rows,scratch)
    k=rows[0]["record_id"]
    t=templates[k]
    other=templates[rows[1]["record_id"]][0][2]
    a=t[0][2]
    offset=13*FS+17
    out=[]
    for which in ("three","one","none"):
        x=np.pad(other,((0,0),(offset,FS*17)),mode="edge")
        keep=[1,0,2,3] if which=="three" else ([1,0] if which=="one" else [1])
        x[keep,offset:offset+WIDTH]=a[keep]
        hits=coarse_scan({k:t},x,algo)[k]
        assert any(idx==0 and abs(at*FS-offset)<=FS*12 for idx,at in hits)
        fft=algo.ExactLagFFTCache(mode="full")
        r,_=compare(k,rows[0],t,x,hits,fft)
        assert (r["strong_positions"]>0)==(which=="three")
        assert (r["candidate_positions"]>0)==(which!="none")
        c=fft.curves(x,a,(k,0))
        assert int((c[:,offset]>=.995).sum())=={"three":3,"one":1,"none":0}[which]
        out.append(dict(condition=which,offset_samples=offset,matching_respiratory_leads=int((c[:,offset]>=.995).sum()),
                        strong_detected=r["strong_positions"]>0,flagged=r["candidate_positions"]>0))
    # Force the first probe to be unusable and make one alternative exactly comparable.
    origins=[s["start_seconds"]*FS for s in rows[0]["templates"]]
    y=np.full((4,max(origins)+WIDTH),np.nan,dtype="<f4")
    ref=[dict(shift_range=[0,1],eligible_leads=[])]
    fft=algo.ExactLagFFTCache(mode="full")
    blank=test(k,rows[0],t,ref,y,fft)
    assert blank["remaining"]==1
    y[:,origins[-1]:origins[-1]+WIDTH]=t[-1][2]
    recovered=test(k,rows[0],t,ref,y,fft)
    assert recovered["remaining"]==0 and recovered["strong_shifts"]==1
    return dict(simulated_controls=out,missing_shift_held=True,alternate_exact_shift_detected=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("scratch",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    result=run(args.scratch)
    print(result)
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")

"""Bound the retention difference across assignments tied on both predeclared matching objectives."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--features", type=Path, required=True)
    p.add_argument("--retention", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    with a.retention.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    study = json.loads(a.retention.read_bytes())
    nights = []
    for row in study["records"]:
        rid = row["record_id"]
        with np.load(a.features/(rid+".npz"), allow_pickle=False) as z:
            starts, votes, stage, good = z["starts"], z["votes"], z["stage"], z["strict"]==0
            actual = np.abs(starts[z["cases"]]-starts[z["ctrls"]]).sum()
            count = len(z["cases"])
        by_sign = []
        for sign in (1,-1):
            num = cost = delta = 0
            for s in range(1,6):
                px = np.flatnonzero((votes==12)&(stage==s))
                nx = np.flatnonzero((votes==0)&(stage==s))
                if not len(px) or not len(nx):
                    continue
                d = np.abs(starts[px,None]-starts[nx])
                penalty = (len(px)+1)*1801
                scale = 2*len(px)+1
                base = np.where((d>=80)&(d<=1800), d, 2*penalty)*scale
                difference = good[px,None].astype(np.int64)-good[nx].astype(np.int64)
                aug = np.concatenate([base+sign*difference, np.full((len(px),len(px)),penalty*scale)],axis=1)
                x,y = linear_sum_assignment(aug)
                keep = y<len(nx)
                i,j = x[keep],y[keep]
                num += len(i)
                cost += int(d[i,j].sum())
                delta += int(difference[i,j].sum())
            if num!=count or cost!=actual:
                raise ValueError("Secondary objective changed pair count or total distance")
            by_sign.append(delta)
        nights.append({"record_id":rid,"pairs":count,"minimum_total_seconds":int(actual),"min_positive_minus_negative_retained":by_sign[0],
                       "max_positive_minus_negative_retained":by_sign[1]})
    out = {"status":"COMPLETE","study":"Post hoc assignment-tie sensitivity; preserve maximum cardinality then minimum total temporal separation in every night/stage.",
           "retention_sha256":digest,"nights":nights,
           "sum":{k:sum(r[k] for r in nights) for k in ("pairs","minimum_total_seconds","min_positive_minus_negative_retained","max_positive_minus_negative_retained")}}
    a.output.write_bytes((json.dumps(out,indent=2)+"\n").encode())
    print(json.dumps(out["sum"]))


if __name__ == "__main__":
    main()

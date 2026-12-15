"""Sensitivity check only. Does not replace the production preprocessing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from read_archives import HERE, process
from read_psg import resampled_view, normalization, strict_starts


def replay(files, unrar):
    specs = json.loads((HERE.parent/"round100/ranges.json").read_text(encoding="utf8"))
    groups = json.loads((HERE.parent/"round100/paired.json").read_text(encoding="utf8"))["sources"]
    expected = json.loads((HERE/"complete.json").read_text(encoding="utf8"))
    results = []

    def compare(hdr, raw, ref, views):
        (a,x,i,p),(b,y,j,q) = views
        assert json.loads(json.dumps([a,b]))==expected[len(results)]["views"]
        u,good_u,_ = resampled_view(hdr, raw, a["flow"])
        v,good_v,_ = resampled_view(hdr, raw, b["flow"])
        assert np.array_equal(u[1:],v[1:],equal_nan=True) and np.array_equal(good_u[1:],good_v[1:])
        mask=good_u & good_v
        A,m1,stats1 = normalization(u,mask)
        B,m2,stats2 = normalization(v,mask)
        assert np.array_equal(A[1:],B[1:],equal_nan=True) and np.array_equal(m1,m2)
        s1,_=strict_starts(m1,A)
        s2,_=strict_starts(m2,B)
        assert np.array_equal(s1,s2)
        shared,ia,ib=np.intersect1d(i,j,return_indices=True)
        assert np.array_equal(p[ia],q[ib])
        matched,ids,_=np.intersect1d(shared,s1,return_indices=True)
        results.append(dict(key=ref["key"],raw_other_three_equal=True,
                            original_scaling_changed_channels=[k for h,k in enumerate(["SpO2","Thor","Abdo"],1)
                                if not np.array_equal(x[h],y[h],equal_nan=True)],
                            shared_scaling_other_three_equal=True,
                            shared_statistics_samples=stats1["statistics_valid_samples"],
                            original_shared_starts=len(shared),conditioned_shared_starts=len(s1),
                            matched_starts=len(matched),matched_positive=int((p[ia[ids]]==1).sum()),
                            matched_start_sha256=sha256(matched.astype("<i8").tobytes()).hexdigest(),
                            admitted=False))

    for file,spec,group in zip(files,specs,groups,strict=True):
        for views,clock in process(file, unrar, spec, group, visit=compare):
            assert json.loads(json.dumps(clock))==expected[len(results)-1]["clock"]
    assert len(results)==len(expected)==33
    return results


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("csa",type=Path)
    ap.add_argument("osa",type=Path)
    ap.add_argument("--unrar",default="unrar")
    args=ap.parse_args()
    print(json.dumps(replay([args.csa,args.osa],args.unrar),indent=2))

"""Count shared, unique and positive starts on the same night, never twice."""
from read_archives import run, process, HERE
from pathlib import Path
import argparse
import json
from hashlib import sha256
import numpy as np


def replay(files, unrar):
    specs = json.loads((HERE.parent/"round100/ranges.json").read_text(encoding="utf8"))
    groups = json.loads((HERE.parent/"round100/paired.json").read_text(encoding="utf8"))["sources"]
    expected = json.loads((HERE/"complete.json").read_text(encoding="utf8"))
    results = []
    for file, spec, group in zip(files, specs, groups, strict=True):
        for views, clock in process(file, unrar, spec, group):
            prev = expected[len(results)]
            assert json.loads(json.dumps([v[0] for v in views])) == prev["views"]
            assert json.loads(json.dumps(clock)) == prev["clock"]
            (a,x,i,p),(b,y,j,q) = views
            common, l, r = np.intersect1d(i,j,assume_unique=True,return_indices=True)
            assert (np.diff(i)>0).all() and (np.diff(j)>0).all()
            assert np.array_equal(p[l],q[r])
            same_other_inputs = np.array_equal(x[1:],y[1:],equal_nan=True)
            results.append(dict(key=a["key"],primary=a["flow"],alternative=b["flow"],
                                shared_starts=len(common),shared_positive=int((p[l]==1).sum()),
                                primary_only=len(i)-len(common),alternative_only=len(j)-len(common),
                                other_three_inputs_identical=same_other_inputs,
                                aligned_starts_sha256=sha256(common.astype("<i8").tobytes()).hexdigest(),
                                shared_labels_sha256=sha256(p[l].astype("i1").tobytes()).hexdigest()))
    assert len(results)==len(expected)==33
    return results


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("csa",type=Path)
    ap.add_argument("osa",type=Path)
    ap.add_argument("--unrar",default="unrar")
    args=ap.parse_args()
    print(json.dumps(replay([args.csa,args.osa],args.unrar),indent=2))

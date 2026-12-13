"""Test the APSAA filter coefficients on an independent 200-Hz WFDB acquisition."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

import numpy as np
from scipy.signal import resample_poly
from verify_apsaa import HERE, KERNEL_SHA, batch, digest


def check(row,h):
    rid=row["record_id"]
    rec=batch.screening
    url=rec.MAT_ROOT+rid+"/"+rid
    raw=row["source_file_sha256"]
    lines=rec.fetch(url+".hea",raw[".hea"]).decode("ascii").splitlines()
    info=lines[0].split()
    if info[:3]!=[rid,"13","200"]:raise ValueError("Unexpected WFDB channel count or sample rate")
    samples=int(info[3])
    body=rec.fetch(url+".mat",raw[".mat"])
    if len(body)!=24+26*samples:raise ValueError("Waveform length does not match header")
    data=np.frombuffer(body,dtype="<i2",offset=24).reshape(samples,13)
    fields=[l.split() for l in lines[1:] if l.strip() and not l.startswith("#")]
    n=(samples//200)*32
    x=np.empty((4,n),dtype="<f4")
    leads=[]
    for k,(role,name) in enumerate(zip(rec.ROLES,("AIRFLOW","SaO2","CHEST","ABD"))):
        j=next(i for i,f in enumerate(fields) if f[-1]==name)
        f=fields[j]
        gain=re.fullmatch(r"([^(/]+)(?:\(([-+]?\d+)\))?/.*",f[2])
        if not gain or f[:2]!=[rid+".mat","16+24"] or len(f)!=9:raise ValueError("Unexpected WFDB encoding")
        v=(data[:,j].astype(np.float64)-int(gain[2] or f[4]))/float(gain[1])
        if k==1:
            default=fixed=v[np.arange(n,dtype=np.int64)*200//32].astype("<f4")
        else:
            default=resample_poly(v,4,25)[:n].astype("<f4")
            fixed=resample_poly(v,4,25,window=h)[:n].astype("<f4")
        diff=default.view("<u4")!=fixed.view("<u4")
        original=row["channel_sha256"][role]
        leads.append(dict(role=role,expected=original,fixed_sha256=digest(fixed),default_sha256=digest(default),
                          fixed_matches=digest(fixed)==original,default_matches=digest(default)==original,
                          differing_samples=int(diff.sum()),peak_absolute_difference=float(np.max(np.abs(fixed[diff].astype(np.float64)-default[diff]))) if diff.any() else 0))
        x[k]=fixed
    buffer=BytesIO()
    np.save(buffer,x,allow_pickle=False)
    actual=sha256(buffer.getvalue()).hexdigest()
    return dict(record_id=rid,source_mat_bytes=len(body),source_mat_sha256=raw[".mat"],source_hea_sha256=raw[".hea"],
                expected_npy_sha256=row["archive_sha256"],fixed_npy_sha256=actual,
                full_array_matches=actual==row["archive_sha256"],shape=list(x.shape),channels=leads)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);args=p.parse_args()
    h=np.array([float.fromhex(v) for v in json.loads((HERE/"fir_coefficients.json").read_bytes())],dtype="<f8")
    if digest(h)!=KERNEL_SHA:raise ValueError("Unexpected filter coefficients")
    rows=json.loads((HERE/"mgh_inputs.json").read_bytes())
    results=[]
    for row in rows:
        result=check(row,h);results.append(result);print(row["record_id"],result["full_array_matches"],flush=True)
    args.output.write_text(json.dumps(dict(records=results,exact_four_channel_arrays=sum(x["full_array_matches"] for x in results),
                                        total=len(rows),strict_added=0),indent=2)+"\n",encoding="utf8")

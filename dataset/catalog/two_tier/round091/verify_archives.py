"""Confirm exact historical probe files without altering the stored signal samples.

The old ZIP layout is serialized in memory. Arithmetic variants are diagnostic:
an archived SHA-256 can confirm bytes but cannot identify a historical library.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from itertools import product
from pathlib import Path
import argparse
import json
import re
import struct
import time
import zlib
from zipfile import ZipFile

import numpy as np
import requests
from scipy.signal import resample_poly
from restore import H, inputs, screen


def member(name,x):
    buf=BytesIO()
    np.save(buf,x,allow_pickle=False)
    raw=buf.getvalue()
    zz=zlib.compressobj(-1,zlib.DEFLATED,-15)
    content=zz.compress(raw)+zz.flush()
    extra=struct.pack("<HHQQ",1,16,len(raw),len(content))
    info=struct.pack("<HHHHHIIIH",20,0,8,0,33,zlib.crc32(raw),len(content),len(raw),len(name))
    local=b"PK\x03\x04"+info+struct.pack("<H",20)+name+extra+content
    central=b"PK\x01\x02"+struct.pack("<H",3*256+20)+info+struct.pack("<HHHHI",0,0,0,0,0o600<<16)
    return local,central,name


def combine(a,b):
    offset=0
    directory=[]
    for local,central,name in (a,b):
        directory.append(central+struct.pack("<I",offset)+name)
        offset+=len(local)
    d=b"".join(directory)
    return a[0]+b[0]+d+struct.pack("<4sHHHHIIH",b"PK\x05\x06",0,0,2,2,len(d),offset,0)


def preceding(q,xx):
    """Recover the sample BEFORE each thoracic template and verify the filter overlap."""
    name=q["record_id"]
    url=screen.MAT_ROOT+name+"/"+name
    hea=screen.fetch(url+".hea",q["source_file_sha256"][".hea"]).decode("ascii").splitlines()
    ns=int(hea[0].split()[3])
    col,=[j for j,a in enumerate(hea[1:]) if a.strip() and a.split()[-1]=="CHEST"]
    hdr=hea[1+col].split()
    gain=re.fullmatch(r"([^(/]+)(?:\(([-+]?\d+)\))?/.*",hdr[2])
    anchors=[]
    centered=[]
    for spec,probe in zip(q["templates"],xx):
        if spec["kind"]==0:
            feat=probe[1].reshape(-1,32).mean(axis=1,dtype=np.float64).astype("<f4")
        else:
            t=spec["start_seconds"]
            lo=24+26*200*(t-1)
            hi=lo+26*400-1
            for attempt in range(3):
                try:
                    with requests.get(url+".mat",headers={"Range":f"bytes={lo}-{hi}"},timeout=(12,35),stream=True) as r:
                        r.raise_for_status()
                        if r.status_code!=206 or r.headers.get("Content-Range")!=f"bytes {lo}-{hi}/{24+26*ns}":
                            raise ValueError("Unexpected range")
                        buf=r.content
                        data=np.frombuffer(buf,dtype="<i2").reshape(400,13)[:,col]
                    break
                except requests.RequestException:
                    if attempt==2:
                        raise
                    time.sleep(2+attempt)
            v=(data.astype(np.float64)-int(gain[2] or hdr[4]))/float(gain[1])
            patch=resample_poly(v,4,25,window=H).astype("<f4")
            assert np.array_equal(patch[32:52],probe[2,:20])
            anchors.append(dict(start_seconds=t,offset=lo,bytes=len(buf),sha256=sha256(buf).hexdigest(),overlap_samples=20))
            feat=np.abs(np.diff(probe[2],prepend=patch[31:32])).reshape(-1,32).mean(axis=1,dtype=np.float64).astype("<f4")
        x=feat.reshape(-1,10).mean(axis=1,dtype=np.float64).astype("<f4")
        centered.append(x-x.mean())
    return np.stack(centered),anchors


def lengths(x):
    """Equivalent L2 norms computed with several precisions and reduction orders."""
    wide=x.astype("f8")
    yield "local",np.linalg.norm(x)
    yield "wide",np.float32(np.linalg.norm(wide))
    yield "wide_dot",np.sqrt(np.float32(np.dot(wide,wide)))
    yield "squares_wide_sum",np.sqrt(np.float32((x*x).sum(dtype="f8")))
    yield "squares_sum",np.sqrt((x*x).sum())
    for width in (1,2,4,8,16,32):
        for fused in (True,False):
            u=np.zeros(width,"f4")
            for j in range(0,len(x),width):
                t=x[j:j+width]
                u[:len(t)]=(u[:len(t)].astype("f8")+t.astype("f8")**2 if fused else u[:len(t)]+t*t)
            key=f"width_{width}_{'single_round' if fused else 'separate'}"
            yield key+"_sum",np.sqrt(u.sum())
            yield key+"_wide",np.sqrt(np.float32(u.sum(dtype="f8")))
            while len(u)>1:
                u=u[0:len(u)//2]+u[len(u)//2:]
            yield key+"_tree",np.sqrt(u[0])
    # Dot kernels can reduce a complete block first, then handle the tail.
    for width in (4,8,16,32):
        cut=(len(x)//width)*width
        blocks=x[:cut].reshape(-1,width)
        tail=x[cut:]
        for order,label in ((blocks,"forward"),(blocks[::-1],"reverse")):
            acc=np.zeros(width,"f4")
            for block in order:
                acc=(acc.astype("f8")+block.astype("f8")**2).astype("f4")
            while len(acc)>1:
                acc=acc[:len(acc)//2]+acc[len(acc)//2:]
            for t,way in ((tail,"seq"),(tail[::-1],"back")):
                val=acc[0]
                for a in t:
                    val=np.float32(float(val)+float(a)**2)
                yield f"block_{width}_{label}_{way}",np.sqrt(val)
            yield f"block_{width}_{label}_wide_tail",np.sqrt(np.float32(float(acc[0])+np.sum(tail.astype("f8")**2)))
            yield f"block_{width}_{label}_pairwise_tail",np.sqrt(acc[0]+np.sum(tail*tail))


def match(q,coarse,xx,scratch):
    second=member(b"signal32.npy",xx)
    def pack(c):
        return combine(member(b"coarse.npy",c),second)
    goal=q["template_archive_sha256"]
    prefix=pack(coarse)
    first=sha256(prefix).hexdigest()
    if first==goal:
        return coarse,prefix,"zip_layout_only",[],[],first
    a=scratch/(q["record_id"]+"_verification.npz")
    if a.is_file():
        with np.load(a,allow_pickle=False) as block:
            c=block["features"]
            anchors=json.loads(block["checks"].item())
    else:
        c,anchors=preceding(q,xx)
        np.savez(a,features=c,checks=json.dumps(anchors))
    assert np.array_equal(np.stack([v/np.linalg.norm(v) for v in c]),coarse)
    # Try one arithmetic convention for every vector first. Then test products
    # of observed L2 results per vector. No arbitrary numerical adjustments.
    table=[dict(lengths(v)) for v in c]
    options=[dict.fromkeys(d.values()) for d in table]
    attempts=set()
    def trial(den):
        if den in attempts:
            return None
        attempts.add(den)
        approx=c/np.asarray(den,dtype="<f4")[:,None]
        blob=pack(approx)
        if sha256(blob).hexdigest()==goal:
            return approx,blob
    for key in table[0]:
        found=trial(tuple(d[key] for d in table))
        if found:
            return *found,"one_norm_rule",[key],anchors,first
    for direction in ("forward","reverse"):
        if direction=="reverse":
            for d,v in zip(table,c):
                d.update({"reverse_"+k:x for k,x in lengths(v[::-1].copy())})
            options=[dict.fromkeys(d.values()) for d in table]
        for den in product(*options):
            found=trial(den)
            if found:
                methods=[next(k for k,v in d.items() if v==n) for d,n in zip(table,den)]
                return *found,"per_vector_norm_check",methods,anchors,first
    return coarse,None,"unconfirmed",[],anchors,first

def one(q,scratch):
    name=q["record_id"]
    verification=scratch/(name+"_verification.json")
    target=scratch/(name+"_verified.npz")
    goal=q["template_archive_sha256"]
    if target.exists() and verification.exists() and sha256(target.read_bytes()).hexdigest()==goal:
        return json.loads(verification.read_bytes())
    raw=(scratch/(name+".npz")).read_bytes()
    proof=json.loads((scratch/(name+".json")).read_bytes())
    assert proof["probe_file_sha256"]==sha256(raw).hexdigest()
    assert proof["reproduced_npy_sha256"]==q["archive_sha256"]
    with np.load(BytesIO(raw),allow_pickle=False) as data:
        coarse=data["coarse"]
        xx=data["signal32"]
    assert xx.shape==(len(q["templates"]),4,19200) and coarse.shape==(len(xx),60)
    c,blob,mode,methods,anchors,first=match(q,coarse,xx,scratch)
    if blob is not None:
        assert sha256(blob).hexdigest()==goal
        with ZipFile(BytesIO(blob)) as z:
            assert z.testzip() is None and z.namelist()==["coarse.npy","signal32.npy"]
        with np.load(BytesIO(blob),allow_pickle=False) as z:
            assert z["signal32"].tobytes()==xx.tobytes() and z["coarse"].tobytes()==c.tobytes()
        target.write_bytes(blob)
    s=dict(record_id=name,ordinal=q["ordinal"],mode=mode,matching_reductions=methods,anchor_checks=anchors,
           probe_count=len(xx),vendor_layout_sha256=proof["probe_file_sha256"],legacy_layout_first_pass=first,
           expected_archive=goal,confirmed_archive_sha256=sha256(blob).hexdigest() if blob is not None else None,
           waveform_member_sha256=sha256(xx.tobytes()).hexdigest(),coarse_changed_values=int((coarse!=c).sum()) if blob else None,
           max_abs_coarse_change=float(np.max(np.abs(c-coarse))) if blob else None)
    verification.write_text(json.dumps(s),encoding="utf8")
    print(q["ordinal"],mode,flush=True)
    return s


def run(scratch,out,partial):
    rows=inputs()
    if partial:
        rows=[q for q in rows if (scratch/(q["record_id"]+".json")).exists()]
    with ThreadPoolExecutor(2) as pool:
        checked=list(pool.map(lambda q:one(q,scratch),rows))
    result=dict(records=checked,verified_archives=sum(i["confirmed_archive_sha256"] is not None for i in checked),
        total=len(rows),strict_added=0,legacy_layout="Unix ZIP, version 2.0, actual 32-bit sizes with ZIP64 extra fields",
        scope="Candidate templates only. Numerical diagnoses are archive compatibility checks, not the identification of historical arithmetic.")
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(len(rows),result["verified_archives"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--partial",action="store_true")
    args=parser.parse_args()
    run(args.scratch,args.out,args.partial)

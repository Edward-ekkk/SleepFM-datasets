"""Independent low-level EDF and TAL re-read of every unanimous positive and its selected negative controls."""
import argparse
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching


def ensure(value, label):
    if not value:
        raise ValueError(label)


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def edf_data(path):
    with path.open("rb") as f:
        header = f.read(256)
        ns = int(header[252:256])
        columns = {}
        for name, w in zip(("label","transducer","unit","pmin","pmax","dmin","dmax","filter","samples","reserved"),
                           (16,80,8,8,8,8,8,80,8,32)):
            columns[name] = [f.read(w).decode("latin-1").strip() for _ in range(ns)]
        ensure(f.tell() == int(header[184:192]), "EDF head lengths")
    widths = np.array(columns["samples"], dtype=int)
    cuts = np.r_[0, widths.cumsum()]
    data = np.memmap(path, mode="r", offset=int(header[184:192]), dtype="<i2", shape=(int(header[236:244]),cuts[-1]))
    return data, cuts, columns


def full_run_max(x, value, a, b):
    # Count local runs directly. Extend runs touching each boundary to their true source length.
    equal = x[a:b] == value
    if not np.any(equal):
        return 0
    endpoints = np.flatnonzero(np.diff(np.r_[False, equal, False]))
    lengths = endpoints[1::2] - endpoints[::2]
    if equal[0]:
        i = a-1
        while i >= 0 and x[i] == value:
            i -= 1
        lengths[0] += a - 1 - i
    if equal[-1]:
        i = b
        while i < len(x) and x[i] == value:
            i += 1
        lengths[-1] += i - b
    return int(max(lengths))


def scan_channels(raw, row, f, tested):
    path = raw/"Resp_events/PSG"/(row["record_id"]+".edf")
    ensure(hash_file(path) == row["source_signal_sha256"], "native EDF binding")
    data, cuts, header = edf_data(path)
    for j, c in enumerate(row["channels"]):
        col = header["label"].index(c["source_channel"])
        x = np.ascontiguousarray(data[:, cuts[col]:cuts[col+1]]).flatten()
        ensure(hashlib.sha256(x.astype("<i4").tobytes()).hexdigest() == c["native_digital_int32_sha256"],
               "independent EDF channel bytes")
        rate = c["native_fs_hz"]
        lo, hi = int(header["dmin"][col]), int(header["dmax"][col])
        pmin, pmax = float(header["pmin"][col]), float(header["pmax"][col])
        if j == 1:
            physical = (x.astype(float)-lo)*(pmax-pmin)/(hi-lo)+pmin
        for k in tested:
            start = int(f["starts"][k])
            a, b = start*rate, (start+80)*rate
            if j == 1:
                values = physical[a:b]
                rawfail = not bool(np.all((values>0) & (values<=100) & np.isfinite(values)))
                fail = rawfail
            else:
                lowrun = full_run_max(x, lo, a, b)
                highrun = full_run_max(x, hi, a, b)
                ensure(max(lowrun, highrun) == f["maxsamples"][j,k], "source run length")
                ensure(int(lowrun>0) + 2*int(highrun>0) == f["polarity"][j,k], "source polarity")
                rawfail = lowrun+highrun>0
                h = rate//32*10 if rate>32 else 0
                z = x[a-h:b+h]
                fail = bool(np.any((z==lo)|(z==hi)))
                if j == 0:
                    z = x[(start+40)*rate:(start+50)*rate]
                    center = np.any((z==lo)|(z==hi))
                    loc = 3 if center else 2 if rawfail else 1 if fail else 0
                    ensure(loc == f["loc"][k], "location of native nasal endpoint")
            ensure(rawfail == bool(f["native"][k] & (1<<j)) and fail == bool(f["strict"][k] & (1<<j)),
                   "direct native/halo window slice")


def annotations(path):
    raw = path.read_bytes()
    for tal in raw[int(raw[184:192]):].split(b"\x00"):
        if not tal:
            continue
        clock, *descriptions = tal.split(b"\x14")
        fields = clock.split(b"\x15")
        t = Decimal(fields[0].decode())
        d = Decimal(fields[1].decode()) if len(fields) == 2 else Decimal(0)
        a = int((t*32).to_integral_value(rounding=ROUND_CEILING))
        b = int(((t+d)*32).to_integral_value(rounding=ROUND_CEILING))
        for name in descriptions:
            if name:
                yield name.decode().split("@@", 1)[0], a, b


def contiguous_five(mask):
    # Validate all 320-sample centers simultaneously with independent sliding rectangular counts.
    c = np.pad(np.cumsum(mask, axis=1, dtype=np.int32), ((0,0),(1,0)))
    return np.any(c[:,160:]-c[:,:-160] == 160, axis=1)


def verify_annotations(raw, row, f):
    names = ["apnea","central apnea","mixed apnea","obstructive apnea","hypopnea","central hypopnea","obstructive hypopnea"]
    centers = 32*(f["starts"]+40)[:,None] + np.arange(320)
    supports, answers, scopes = [], [], []
    n = row["recording_seconds"]*32
    for ref in row["ratings"]:
        name = row["record_id"] + "_manual_scorer" + str(ref["scorer"]) + ".edf"
        path = raw/"Resp_events/Annotations/manual"/name
        ensure(hash_file(path) == ref["manual_edf_sha256"], "source score hash")
        stage, label = np.zeros(n, np.uint8), np.zeros(n, np.uint8)
        lights = {}
        for t, a, b in annotations(path):
            if t in ("Lights on","Lights off"):
                lights[t] = a
            elif t in ("Sleep stage N1", "Sleep stage N2", "Sleep stage N3", "Sleep stage R"):
                stage[a:b] = {"Sleep stage N1":1,"Sleep stage N2":2,"Sleep stage N3":3,"Sleep stage R":4}[t]
            elif t.lower() in names:
                label[a:b] |= 1 << names.index(t.lower())
        observed_stage = stage[centers]
        st = np.where(np.all(observed_stage==observed_stage[:,:1], axis=1), observed_stage[:,0], 5)
        ensure(np.array_equal(st, f["stage"]), "clinical exact stage category")
        known = (centers[:,0]>=lights["Lights off"]) & (centers[:,-1]<lights["Lights on"]) & np.all(observed_stage>0, axis=1)
        scopes.append(known)
        ct = label[centers]
        answers.append(contiguous_five(ct!=0) & known)
        types = np.zeros(len(ct), np.uint8)
        for j in range(7):
            types |= contiguous_five((ct & (1<<j))!=0).astype(np.uint8) << j
        supports.append(types)
    vote = np.sum(answers,axis=0)
    vote[~np.all(scopes,axis=0)] = -1
    ensure(np.array_equal(vote,f["votes"]), "independent full-window votes")
    positive = vote==12
    by_type = np.array(supports)[:,positive]
    names_expected = np.full(positive.sum(), 7)
    for j in range(7):
        names_expected[(by_type==(1<<j)).all(axis=0)] = j
    broad = np.full(positive.sum(),2)
    broad[((by_type>0)&(by_type<16)).all(axis=0)] = 0
    broad[((by_type!=0)&((by_type%16)==0)).all(axis=0)] = 1
    ensure(np.array_equal(names_expected,f["subtype"][positive]) and np.array_equal(broad, f["family"][positive]),
           "all positive subtype groups")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "features","parent-audit","results","protocol","output"):
        p.add_argument("--"+name, type=Path, required=True)
    a = p.parse_args()
    audit, result = [json.loads(path.read_bytes()) for path in (a.parent_audit,a.results)]
    ensure(result["protocol_sha256"] == hash_file(a.protocol), "protocol digest")
    rrows = {r["record_id"]:r for r in result["records"]}
    out = []
    for row in audit["records"]:
        rid = row["record_id"]
        with np.load(a.features/(rid+".npz"), allow_pickle=False) as z:
            f = dict(z)
        pos = np.flatnonzero(f["votes"]==12)
        tested = np.union1d(pos, f["ctrls"])
        scan_channels(a.raw, row, f, tested)
        verify_annotations(a.raw,row,f)
        nmax = 0
        for stage in range(1,6):
            pstart = f["starts"][(f["votes"]==12)&(f["stage"]==stage)]
            nstart = f["starts"][(f["votes"]==0)&(f["stage"]==stage)]
            if len(pstart) and len(nstart):
                d = np.abs(pstart[:,None]-nstart)
                possible = csr_matrix((d>=80)&(d<=1800))
                nmax += int(np.sum(maximum_bipartite_matching(possible, perm_type="column")>=0))
        ensure(nmax == len(f["ctrls"]) and len(np.unique(f["ctrls"])) == nmax, "maximal unique matched controls")
        reported = rrows[rid]["groups"]["unanimous_positive"]
        ensure(reported["centers"] == len(pos) and reported["valid"] == int((f["strict"][pos]==0).sum()),
               "published positive exposure")
        out.append({"record_id": rid, "geometric_centers_independently_relabelled": len(f["votes"]),
                    "unanimous_positive_contexts_native_rechecked": len(pos), "maximal_matched_negative_contexts_native_rechecked": nmax})
    receipt = {"status":"VERIFIED", "retention_sha256":hash_file(a.results), "protocol_sha256":hash_file(a.protocol), "records":out}
    a.output.write_bytes((json.dumps(receipt, indent=2)+"\n").encode())
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()

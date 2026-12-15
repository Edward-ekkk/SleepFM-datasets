"""Reconstruct values before the historical masks for duplicate diagnostics only.

Usage: python original_signals.py SN1.edf SN4.edf patient_26.h5
Use the exact original files in the source list. This only prints checksums
and counts. Never use values outside the quality mask for training.
"""
import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import sys
import h5py
import numpy as np
import pyedflib
from scipy.ndimage import maximum_filter1d
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
CAT = HERE.parent
DATASET = CAT.parents[1]

def original_list():
    dutch = json.loads((CAT/"round089/native_psgipa.json").read_bytes())["results"]
    edge = json.loads((CAT/"round089/native_osasud.json").read_bytes())
    return {**{r["reference"]:(r["url"],r["sha256"],r["bytes"]) for r in dutch},
            "patient_26":(edge["native_archive_url"],edge["native_sha256"],edge["bytes"])}

def digest(array):
    return sha256(array.astype("<f8").tobytes()).hexdigest()

def rebuild(name, path):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    url,expected,size = original_list()[name]
    assert path.stat().st_size == size and sha256(path.read_bytes()).hexdigest() == expected
    italy = name == "patient_26"
    version = "remaining_v1" if italy else "additional_v1"
    ds = "OSASUD" if italy else "PSG_IPA"
    table = DATASET/"experiment_ready"/version/"all_records.jsonl"
    records = map(json.loads,table.read_text("utf-8-sig").splitlines())
    row, = (r for r in records if r["record_id"] == name and r["dataset_id"] == ds)
    h = row["normalization"]
    outputs,masks,channel_checks = [],[],[]
    if italy:
        reader = h5py.File(path,"r")
    else:
        with path.open("rb") as f:
            assert b"EDF+D" not in f.read(256)[192:236]
        reader = pyedflib.EdfReader(str(path))
    with reader as source:
        for lead in (0,2,3):
            ch = row["channels"][lead]
            label = ch["source_channel"]
            rate = int(ch["native_fs_hz"])
            if italy:
                raw = source["waveforms/"+label]
                v = raw["values"][:].ravel()
                assert raw["valid"][:].all() and np.isfinite(v).all()
                assert raw.attrs["modal_samples_per_one_second_row"] == rate
                sig = sha256(v.astype("<f4").tobytes()).hexdigest()
                assert sig == ch["native_float32_sha256"]
                ratio = Fraction(32,rate)
                y = resample_poly(v.astype("f8"),ratio.numerator,ratio.denominator,padtype="constant")
                omit = np.zeros(len(y),dtype=bool)
                omit[:64] = omit[-64:] = True
                endpoint_samples = None
            else:
                labels = source.getSignalLabels()
                assert labels.count(label) == 1
                i = labels.index(label)
                assert source.getSampleFrequency(i) == rate and rate in (32,256)
                v = source.readSignal(i)
                assert len(v) == ch["native_samples"] and np.isfinite(v).all()
                raw = source.readSignal(i,digital=True)
                sig = sha256(raw.astype("<i4").tobytes()).hexdigest()
                assert sig == ch["native_digital_int32_sha256"]
                hit = (raw==source.getDigitalMinimum(i)) | (raw==source.getDigitalMaximum(i))
                endpoint_samples = int(hit.sum())
                d = rate//32
                y = v if d == 1 else resample_poly(v,1,d)
                omit = hit if d == 1 else maximum_filter1d(hit.astype("u1"),size=20*d+1,
                    mode="constant",cval=1).reshape(-1,d).any(axis=1)
            out = ((y.astype("f4").astype("f8")-h["mean"][lead])/h["std"][lead]).astype("f4")
            assert len(omit) == len(out) and np.isfinite(out).all()
            outputs.append(out)
            masks.append(omit)
            channel_checks.append(dict(hz=rate,native_sha256=sig,endpoint_samples=endpoint_samples,
                                       excluded_32hz=int(omit.sum())))
    full = np.stack(outputs)
    masked = full.copy()
    mask = np.stack(masks)
    masked[mask] = np.nan
    stats = dict(original_sha256=expected,bytes=size,channels=channel_checks,original_url=url,
                 masked_f64_sha256=digest(masked),unmasked_f64_sha256=digest(full),width=full.shape[1])
    return stats, masked, full

def apply_verified_copy(archived, extra, spec):
    assert digest(archived) == spec["masked_f64_sha256"]
    x = archived.copy()
    x[~np.isfinite(x)] = extra
    assert np.isfinite(x).all() and digest(x) == spec["unmasked_f64_sha256"]
    return x

if __name__ == "__main__":
    keys = list(original_list())
    assert keys == ["SN1_SleepStages","SN4_LimbMovements","patient_26"]
    if len(sys.argv)!=4:
        raise SystemExit(__doc__)
    for k,name in zip(keys,sys.argv[1:]):
        print(k,json.dumps(rebuild(k,Path(name))[0],indent=2))

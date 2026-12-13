"""Exercise the frozen duplicate screener on the two original APSAA airflow sensors.

Originals may be supplied as an author ZIP or an extracted directory. The output
contains aggregate checks, no waveforms. The last two checks are planted controls.
"""
import argparse
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
FS=32
WIDTH=FS*600
ALGORITHM="d6d24b95600a59b7244a9a68193ff7bb46a2a9ca56c191c0273ef7e4bc492f16"


def source_bytes(location,member):
    if location.is_file():
        with ZipFile(location) as z:
            return z.read(member)
    for name in (location/member,location/Path(member).name,location/member.replace("/","__")):
        if name.is_file():
            return name.read_bytes()
    raise FileNotFoundError(member)


def run(algopath,location):
    if sha256(algopath.read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=ALGORITHM:
        raise ValueError("Frozen algorithm differs")
    spec=importlib.util.spec_from_file_location("screen",algopath)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    meta=json.loads((HERE/"control_inputs.json").read_bytes())
    channels={}
    for row in meta["channels"]:
        body=source_bytes(location,row["member"])
        if len(body)!=row["bytes"] or sha256(body).hexdigest()!=row["sha256"]:
            raise ValueError("Original sensor file identity differs")
        raw=np.loadtxt(BytesIO(body),skiprows=1,dtype=np.float64)
        hz=row["native_Hz"];n=meta["common_seconds"]*FS
        if row["role"]=="SpO2":
            value=raw[np.arange(n)*hz//FS]
        else:
            value=resample_poly(raw,FS,hz)[:n]
        channels[row["role"]]=value.astype(np.float32)
    pressure=np.stack([channels[k] for k in ("Flow","SpO2","Thor","Abdo")])
    thermal=np.vstack([channels["Thermal"],pressure[1:]])
    pfeat=mod.signal_features(pressure)[1];tfeat=mod.signal_features(thermal)[1]
    assert np.array_equal(pfeat,tfeat,equal_nan=True)
    for phase in range(10):
        assert np.array_equal(mod.coarse(pfeat[:,phase:]),mod.coarse(tfeat[:,phase:]),equal_nan=True)
    rows=[]
    cache=mod.ExactLagFFTCache(mode="full")
    for second in range(900,meta["common_seconds"]-900-612,600):
        start=second*FS
        q=pressure[:,start:start+WIDTH]
        lo=start-12*FS;hi=start+WIDTH+12*FS
        native=cache.curves(pressure[:,lo:hi],q,second)
        other=cache.curves(thermal[:,lo:hi],q,second)
        assert native.shape==(3,769) and np.array_equal(native[1:],other[1:])
        rows.append(dict(start_second=second,native_pressure_flow_at_zero=float(native[0,12*FS]),
                         native_thermal_flow_at_zero=float(other[0,12*FS]),
                         maximum_replacement_delta_flow=float(np.abs(native[0]-other[0]).max())))
    # Plant one known copy into a different measured segment. Select the first
    # preordered separated pair whose unmodified three-lead curves are all below .95.
    for row in rows[1:]:
        t=rows[0]["start_second"];q=pressure[:,t*FS:t*FS+WIDTH]
        s=row["start_second"]*FS
        original=np.copy(pressure[:,s-12*FS:s+WIDTH+12*FS])
        native=cache.curves(original,q,("planted",t))
        if native.max()>=.95:continue
        zero=12*FS
        test=original.copy();test[0,zero:zero+WIDTH]=q[0]
        single=cache.curves(test,q,("planted",t))
        assert np.array_equal(single[1:],native[1:]) and float(single[0,zero])>.995
        assert np.sort(single,axis=0)[-2].max()<=.995 and np.any(single.max(axis=0)>=.95)
        test[2,zero:zero+WIDTH]=q[2]
        double=cache.curves(test,q,("planted",t))
        assert np.sort(double,axis=0)[-2,zero]>.995
        planted=dict(query_second=t,reference_second=s//FS,different_measured_segment_native_max=float(native.max()),
                     one_lead_planted_max=float(single.max()),one_lead_planted_second_highest_max=float(np.sort(single,axis=0)[-2].max()),
                     two_leads_planted_second_highest_at_inserted_lag=float(np.sort(double,axis=0)[-2,zero]))
        break
    else:
        raise ValueError("Control construction has no qualifying background segment")
    return dict(official_source=meta["official_archive"],record_id=meta["record_id"],frozen_algorithm_sha256=ALGORITHM,
                official_native_csvs_checked=5,complete_common_seconds=meta["common_seconds"],
                per_second_coarse_feature_arrays_equal=True,ten_grid_origins_equal=True,ten_minute_contexts=len(rows),
                native_lag_occurrences_with_exactly_equal_unchanged_belt_curves=len(rows)*769,
                contexts_with_different_flow_curve=sum(r["maximum_replacement_delta_flow"]>0 for r in rows),
                minimum_zero_lag_same_night_pressure_thermal_abs_correlation=min(r["native_thermal_flow_at_zero"] for r in rows),
                contexts=rows,planted_controls=planted,new_training_waveforms_read=0,new_strict_nights=0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("frozen_algorithm",type=Path);p.add_argument("originals",type=Path);p.add_argument("output",type=Path)
    args=p.parse_args();args.output.write_text(json.dumps(run(args.frozen_algorithm,args.originals),indent=2)+"\n",encoding="utf8")

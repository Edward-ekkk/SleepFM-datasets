"""Check three public file layouts without extracting local archives."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd


def bench(path):
    with ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError("Invalid ZIP checksum")
        edfs = [k for k in z.namelist() if k.lower().endswith(".edf")]
        trials = [k for k in z.namelist() if k.lower().endswith(".txt")]
        if len(edfs) != 1 or len(trials) != 6:
            raise ValueError("Wrong bench archive")
        raw = z.read(edfs[0])
        table = []
        for name in trials:
            with z.open(name) as f:
                frame = pd.read_csv(f, sep="\t")
            diff = np.diff(frame["Time"])
            table.append(dict(rows=len(frame), columns=list(frame),
                              nonincreasing_steps=int((diff <= 0).sum()),
                              other_than_50ms=int((np.abs(diff-0.05)>0.0001).sum())))
    n = int(raw[252:256])
    duration = int(raw[244:252])
    records = int(raw[236:244])
    header = int(raw[184:192])
    count = [int(raw[256+216*n+8*j:264+216*n+8*j]) for j in range(n)]
    if header != 256*(n+1) or header+2*records*sum(count) != len(raw):
        raise ValueError("Invalid EDF length")
    data = np.frombuffer(raw, dtype="<i2", offset=header).reshape(records, sum(count))
    signals = {}
    for j, m in enumerate(count):
        name = raw[256+16*j:272+16*j].decode("ascii").strip()
        a = sum(count[:j])
        values = data[:, a:a+m]
        signals[name] = dict(hz=m/duration, samples=values.size,
                             nonconstant=bool(values.min() != values.max()),
                             digital_sha256=sha256(values.tobytes()).hexdigest())
    return dict(seconds=duration*records, edf_sha256=sha256(raw).hexdigest(), signals=signals, bench_tables=table)


def feature_csv(path):
    df = pd.read_csv(path, compression="zip")
    unique = df.groupby(["patient", "timestamp"], dropna=False)["event"].nunique()
    oxygen = df[[c for c in df.columns if c.startswith("SpO2_t")]]
    return dict(rows=len(df), columns=len(df.columns), keys=len(unique),
                patients=int(df["patient"].nunique()), distinct_events_per_key=unique.value_counts().to_dict(),
                keys_with_several_events=int((unique > 1).sum()),
                spo2_columns=oxygen.shape[1], spo2_over_100=int(oxygen.gt(100).sum().sum()),
                spo2_below_zero=int(oxygen.lt(0).sum().sum()),
                rows_with_oxygen_outside_0_100=int((oxygen.lt(0) | oxygen.gt(100)).any(axis=1).sum()),
                rows_beyond_first_per_key=len(df)-len(unique),
                scope="Only the exported fields were inspected. The timestamp encoding is not assumed to be a unique sample key.")


def summary(path):
    df = pd.read_csv(path)
    return dict(rows=len(df), columns=len(df.columns), users=int(df.user_id.nunique()),
                unique_user_nights=len(df.drop_duplicates(["user_id", "night_id"])),
                nonempty_ahi=int(df.AHI.notna().sum()))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("bench_zip", type=Path)
    p.add_argument("os_csv_zip", type=Path)
    p.add_argument("patients_csv", type=Path)
    args = p.parse_args()
    print(json.dumps(dict(bench=bench(args.bench_zip), features=feature_csv(args.os_csv_zip),
                          eeg_table=summary(args.patients_csv)), indent=2))

"""Read the published processed thermistor trace and MATLAB inhalation indices."""

import argparse
import json
from pathlib import Path

import h5py
import numpy as np


def read_inhale_peaks(path):
    with h5py.File(path, "r") as f:
        values = f["graphelements/inhale_peaks"][...].ravel()
    if not np.isfinite(values).all() or not np.equal(values, np.rint(values)).all():
        raise ValueError("Expected finite integer-valued MATLAB sample indices")
    indices = values.astype(np.int64) - 1
    if np.any(indices < 0) or np.any(np.diff(indices) <= 0):
        raise ValueError("Expected increasing positive MATLAB sample indices")
    return indices


def read_session(recording, landmarks):
    if not recording.name.endswith("_dat.mat") or landmarks.name != recording.name.removesuffix("_dat.mat") + "_graphelements.mat":
        raise ValueError("Select the two files for the same session")
    with h5py.File(recording, "r") as f:
        data = f["data_all"]
        labels = ["".join(map(chr, f[ref][...].ravel())) for ref in data["label"][...].ravel()]
        if labels.count("resp") != 1:
            raise ValueError("Expected a single author-labelled resp channel")
        fs = float(data["fsample"][0, 0])
        if not np.isfinite(fs) or fs <= 0:
            raise ValueError("Invalid sampling rate")

        def single_cell(field):
            refs = data[field][...].ravel()
            if refs.size != 1:
                raise ValueError("Expected a single continuous-array FieldTrip cell for " + field)
            return f[refs[0]]

        times = single_cell("time")[...].ravel()
        trial = single_cell("trial")
        if trial.shape != (times.size, len(labels)):
            raise ValueError("The time vector, signal matrix and channel labels disagree")
        signal = trial[:, labels.index("resp")]
        scoring = single_cell("scoring")[...].ravel()
        bounds = data["sampleinfo"][...].ravel()
        if not np.array_equal(bounds, [1, times.size]) or scoring.size != times.size:
            raise ValueError("Unsupported sample origins or scoring length")
    if not np.isfinite(times).all() or np.any(np.diff(times) <= 0):
        raise ValueError("Invalid author time vector")
    indices = read_inhale_peaks(landmarks)
    if np.any(indices >= times.size):
        raise ValueError("Inhalation marker exceeds session samples")
    gaps_after = np.flatnonzero(~np.isclose(np.diff(times), 1 / fs, atol=1e-8, rtol=0))
    return {"rate_hz":fs, "time_seconds":times, "resp":signal, "author_scoring":scoring,
            "inhale_indices":indices, "inhale_time_seconds":times[indices],
            "gaps_after_indices":gaps_after}


def summarize(session):
    times = session["time_seconds"]
    fs = session["rate_hz"]
    gaps = np.diff(times)[session["gaps_after_indices"]]
    durations = gaps - 1/fs
    return dict(author_frequency_hz=fs,resp_samples=len(times),finite_resp_samples=int(np.isfinite(session["resp"]).sum()),
                first_time_seconds=float(times[0]),last_time_seconds=float(times[-1]),timestamp_span_seconds=float(times[-1]-times[0]),
                nonstandard_sample_steps=len(gaps),gap_seconds_beyond_normal_steps=float(np.sum(durations)),
                largest_between_sample_step_seconds=float(gaps.max()) if gaps.size else None,
                inhale_peaks=len(session["inhale_indices"]),finite_peak_values=int(np.isfinite(session["resp"][session["inhale_indices"]]).sum()))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("recording", type=Path)
    p.add_argument("landmarks", type=Path)
    args=p.parse_args()
    print(json.dumps(summarize(read_session(args.recording,args.landmarks)),indent=2))

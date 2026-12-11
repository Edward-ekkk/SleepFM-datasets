"""Read the author-provided nasal traces, sample interval and diary-based indices."""

from dataclasses import dataclass
from math import isfinite

import numpy as np
from scipy.io import loadmat


@dataclass(frozen=True)
class NasalRecording:
    pressure_channels: np.ndarray
    sample_interval_seconds: float
    sleep_index_matlab: int | float
    wake_index_matlab: int | float


def read_nasal_recording(path):
    """Keep both column order and the original MATLAB indexing convention."""
    keys = ("Data", "SampleLength", "SleepIndex", "WakeUpIndex")
    values = loadmat(path, variable_names=keys)
    channels = values["Data"]
    if channels.ndim != 2 or channels.shape[1] != 2:
        raise ValueError("Expected two nasal channels")
    interval = values["SampleLength"].item()
    if not isfinite(interval) or interval <= 0:
        raise ValueError("Invalid sample interval in the original file")
    return NasalRecording(channels, interval, values["SleepIndex"].item(), values["WakeUpIndex"].item())

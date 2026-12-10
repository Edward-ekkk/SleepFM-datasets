"""Read the released Figure 2A task traces from Zenodo record 18791231.

The figure file stores one continuous analysis trace per condition group.
It contains no sample timestamps or sampling-rate field. The 500 Hz time
axis uses the published analysis protocol and starts at zero for each trace.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.io import loadmat


@dataclass
class TaskAirflow:
    samples: np.ndarray
    sniff_samples_matlab: dict[str, np.ndarray]
    nominal_hz: float = 500.0

    @property
    def time_seconds(self) -> np.ndarray:
        return np.arange(self.samples.size) / self.nominal_hz

    def sniff_indices(self, stimulus: str) -> np.ndarray:
        """Convert the author's one-based MATLAB indices to Python indices."""
        return self.sniff_samples_matlab[stimulus] - 1


def read_figure2a(path: Path | str) -> dict[str, TaskAirflow]:
    """Return both task traces with author-supplied air and odor sniff landmarks."""
    data = loadmat(path, variable_names=["data_fig2a"], simplify_cells=True)
    if not isinstance(data.get("data_fig2a"), dict):
        raise ValueError("Expected the data_fig2a MATLAB struct")
    fields = data["data_fig2a"]
    records = {}
    for group in ("anosmic", "normosmic"):
        samples = np.asarray(fields[f"resp_{group}"])
        if samples.ndim != 1 or not samples.size or samples.dtype.kind != "f":
            raise ValueError(f"Invalid respiratory vector for {group}")
        landmarks = {}
        for stimulus in ("air", "odor"):
            points = np.asarray(fields[f"sniffonsets_{stimulus}_{group}"])
            if points.ndim != 1 or points.dtype.kind not in "iu":
                raise ValueError(f"Invalid sample indices for {group}/{stimulus}")
            if np.any((points < 1) | (points > samples.size)):
                raise ValueError(f"Out-of-range sample index for {group}/{stimulus}")
            landmarks[stimulus] = points.astype(np.int64)
        records[group] = TaskAirflow(samples, landmarks)
    return records

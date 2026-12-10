"""Read the 1,030-column Timpel Enlight export defined by eitprocessing.

Each block exposes EIT images, airway pressure, device flow, volume, and
device minimum, maximum, and QRS markers. The nominal clock starts at zero.
The -1000 sentinel applies only to image pixels. Auxiliary values retain
their source scale and need independent calibration for physical analyses.
"""
from dataclasses import dataclass
from itertools import islice
from pathlib import Path
from typing import Iterator

import numpy as np


@dataclass
class TimpelBlock:
    frame_start: int
    nominal_seconds: np.ndarray
    image: np.ndarray
    pressure: np.ndarray
    flow: np.ndarray
    volume: np.ndarray
    minimum_marker: np.ndarray
    maximum_marker: np.ndarray
    qrs_marker: np.ndarray


def read_blocks(path: Path | str, rows_per_block: int = 512) -> Iterator[TimpelBlock]:
    if rows_per_block <= 0:
        raise ValueError("rows_per_block must be positive")
    first = 0
    with Path(path).open("rb") as stream:
        while lines := list(islice(stream, rows_per_block)):
            values = np.loadtxt(lines, delimiter=",", comments=None, ndmin=2)
            if values.shape != (len(lines), 1030):
                raise ValueError(f"Expected 1030 numeric fields per frame near frame {first}")
            images = values[:, :1024].copy().reshape(-1, 32, 32)
            images[images == -1000] = np.nan
            stop = first + len(lines)
            yield TimpelBlock(first, np.arange(first, stop) / 50.0, images, *values[:, 1024:].T)
            first = stop
    if first == 0:
        raise ValueError("No frames in Timpel export")

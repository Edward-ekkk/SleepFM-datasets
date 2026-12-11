"""Read the original Nasal Holter CSV without changing its time or pressure scales."""

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HolterSample:
    time: str
    pressure1: float | None
    pressure2: float | None
    temperature1: float | None
    temperature2: float | None
    motion_xyz: tuple
    counter: str
    session: str


def iter_holter(path):
    """Preserve empty measurements and the device's time, counter and session fields."""
    columns = {"time", "pressure1", "pressure2", "temperature1", "temperature2",
               "x", "y", "z", "counter", "session"}
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, skipinitialspace=True)
        if not rows.fieldnames or set(rows.fieldnames) != columns:
            raise ValueError("Unexpected author CSV column layout")

        def number(value):
            return float(value) if value is not None and value.strip() else None

        for row in rows:
            yield HolterSample(row["time"], number(row["pressure1"]), number(row["pressure2"]),
                               number(row["temperature1"]), number(row["temperature2"]),
                               tuple(number(row[axis]) for axis in ("x", "y", "z")),
                               row["counter"], row["session"])

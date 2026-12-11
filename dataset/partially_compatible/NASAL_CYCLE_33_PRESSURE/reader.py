"""Stream the original right and left nasal pressure channels in volts."""

import csv
from io import TextIOWrapper
from pathlib import PurePosixPath
from zipfile import ZipFile


def iter_pressure(archive_path, subject):
    """Yield (source timestamp, right volts, left volts) for one numbered file."""
    if type(subject) is not int or not 1 <= subject <= 33:
        raise ValueError("subject must be an integer from 1 to 33")
    filename = f"sbj{subject}.txt"
    with ZipFile(archive_path) as archive:
        members = [name for name in archive.namelist() if PurePosixPath(name).name == filename]
        if len(members) != 1:
            raise ValueError(f"Expected one {filename} in the archive")
        with archive.open(members[0]) as raw, TextIOWrapper(raw, encoding="ascii", newline="") as text:
            rows = csv.reader(text, delimiter="\t")
            header = next(rows)
            if len(header) != 3 or header[0].strip() != "Timestamp":
                raise ValueError(f"Unexpected column header in {filename}")
            for row in rows:
                if not row:
                    continue
                stamp, right, left = row
                yield stamp, float(right), float(left)

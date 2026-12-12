"""Read one synchronized respiratory-rate table from the CTU authors' DATA.zip."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import re

from matio import load_from_mat


def recordings(archive):
    with ZipFile(archive) as source:
        return sorted(n for n in source.namelist() if re.fullmatch(r"synced_data/k[0-9]+\.mat", n))


def read_record(archive, member):
    if not re.fullmatch(r"synced_data/k[0-9]+\.mat", member):
        raise ValueError("Choose a member from recordings(archive).")
    with ZipFile(archive) as source, TemporaryDirectory() as tmp:
        # mat-io expects a filesystem path. Only the selected member is materialized.
        local = Path(tmp) / "measurements.mat"
        local.write_bytes(source.read(member))
        frame = load_from_mat(str(local))["D"]
    required = {"Time", "RR_EKG", "RR_CO2", "RR_AF", "RR_Watch"}
    if not required.issubset(frame.columns):
        raise ValueError("Unexpected source columns")
    return frame


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    args = parser.parse_args()
    names = recordings(args.zip)
    print("Measurement files:", len(names))
    first = read_record(args.zip, names[0])
    print(names[0], len(first), "time points", list(first.columns))

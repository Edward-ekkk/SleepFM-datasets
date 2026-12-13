"""Read the three native signal clocks in the publisher's original S2 archive."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import h5py
import numpy as np

ARCHIVE = Path(__file__).parent / "data/pone.0179030.s002.zip"
EXPECTED = "349ff26ef88b979eab20283ef0de29a30b3e29d1abd01d3041a77a3636ac9a84"


def read_sample(archive=ARCHIVE):
    payload = Path(archive).read_bytes()
    if sha256(payload).hexdigest() != EXPECTED:
        raise ValueError("Archive differs from the verified PLOS S2 file")
    with ZipFile(BytesIO(payload)) as zipped:
        mat = zipped.read("Breath_detection_sourcecodes/Sample_data.mat")
    signals = {}
    with h5py.File(BytesIO(mat), "r") as source:
        for name in ("Flow", "Pepi", "Pmask"):
            channel = source[name]
            times = np.asarray(channel["times"], dtype=float).ravel()
            values = np.asarray(channel["values"], dtype=float).ravel()
            interval = float(channel["interval"][0, 0])
            if (times.shape != values.shape or times.size != int(channel["length"][0, 0])
                    or not np.isfinite(values).all() or interval <= 0
                    or not np.allclose(np.diff(times), interval, rtol=0, atol=1e-9)):
                raise ValueError(f"Invalid clock or payload for {name}")
            units = "".join(chr(int(c)) for c in channel["units"][:].ravel()).rstrip("\x00")
            signals[name] = {"times": times, "values": values, "units": units, "fs": 1 / interval}
    return signals


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", nargs="?", type=Path, default=ARCHIVE)
    signals = read_sample(cli.parse_args().archive)
    print(json.dumps({name: {"samples": len(s["values"]), "fs": s["fs"], "units": s["units"],
                             "start_seconds": s["times"][0], "last_sample_seconds": s["times"][-1]}
                      for name, s in signals.items()}, indent=2))

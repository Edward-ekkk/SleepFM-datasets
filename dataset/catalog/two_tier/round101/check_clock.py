"""Independent marker check for Zenodo 7822289. No lag is estimated or applied.

Compare scored desaturation nadirs with native SpO2 during the specified XML
interval and four shifted controls. Compare only intervals available in every
view. The result does not establish who scored the events or their completeness.
"""
from pathlib import Path
from decimal import Decimal, ROUND_CEILING
from xml.etree import ElementTree
from hashlib import sha256
import sys
import json
import argparse
import numpy as np

HERE = Path(__file__).resolve().parent
if (HERE.parent / "round100").is_dir():
    sys.path.insert(0, str(HERE.parent / "round100"))
from read_psg import chunks, read_native, check_archive, samples, require
from inspect_psg import HERE as PREV

SHIFTS = (-60, -29, 0, 29, 60)


def markers(xml):
    x = ElementTree.fromstring(xml)
    for event in x.findall(".//ScoredEvent"):
        if event.findtext("Name") != "SpO2 desaturation":
            continue
        start = Decimal(event.findtext("Start"))
        end = start + Decimal(event.findtext("Duration"))
        nadir = int(event.findtext("LowestSpO2"))
        require(end > start and 0 < nadir <= 100, "Invalid marker")
        yield start, end, nadir


def compare(spo2, hz, xml):
    """Half-open interval, no interpolation. Exclude nonpositive or invalid samples."""
    def index(x):
        return int((x*hz).to_integral_value(rounding=ROUND_CEILING))

    total = n_edge = n_invalid = 0
    pos = []
    errors = []
    invalid = np.r_[0, np.cumsum((spo2 <= 0) | (spo2 > 100) | ~np.isfinite(spo2))]
    for start, end, low in markers(xml):
        total += 1
        bounds = [(index(start+s), index(end+s)) for s in SHIFTS]
        if any(a < 0 or b > len(spo2) or b <= a for a, b in bounds):
            n_edge += 1
            continue
        if any(invalid[a] != invalid[b] for a, b in bounds):
            n_invalid += 1
            continue
        errors.append([int(np.floor(spo2[a:b].min()+0.5))-low for a, b in bounds])
        pos.append(int(3*index(start)//len(spo2)))
    err = np.array(errors, dtype=np.int64).reshape(-1, len(SHIFTS))

    def metrics(x):
        return dict(compared=len(x), exact=int((x == 0).sum()),
                    within_one=int((np.abs(x) <= 1).sum()), absolute_error_sum=int(np.abs(x).sum()))

    return dict(markers=total, outside_or_empty=n_edge, invalid=n_invalid, common=len(err),
                shifts={str(s): metrics(err[:, j]) for j, s in enumerate(SHIFTS)},
                zero_by_third=[metrics(err[np.array(pos, dtype=int) == j, SHIFTS.index(0)])
                               for j in range(3)])


def pair(f, spec, j, ref, prefix, ending):
    edf, xml = spec["index"]["members"][2*j:2*j+2]
    scores = b"".join(chunks(f, xml, prefix, ending))
    require(sha256(scores).hexdigest() == ref["xml_sha256"], "XML mismatch")
    hdr, raw, digest = read_native(f, edf, prefix, ending, ref)
    ch = hdr["channels"]["SpO2"]
    z = samples(raw["SpO2"].reshape(-1), ch)
    return dict(key=ref["key"], signal_sha256=digest, hz=ch["hz"], **compare(z, ch["hz"], scores))


def run(folder):
    specs = json.loads((PREV/"ranges.json").read_text(encoding="utf8"))
    groups = json.loads((PREV/"paired.json").read_text(encoding="utf8"))["sources"]
    for spec, group in zip(specs, groups, strict=True):
        path = folder/spec["name"]
        check_archive(path, spec)
        with path.open("rb") as f:
            prefix = f.read(spec["index"]["first_offset"])
            f.seek(-8, 2)
            ending = f.read()
            for j, ref in enumerate(group["records"]):
                yield pair(f, spec, j, ref, prefix, ending)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive_folder", type=Path)
    for row in run(parser.parse_args().archive_folder):
        print(json.dumps(row), flush=True)

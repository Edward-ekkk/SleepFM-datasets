"""Check published group counts with anonymised EDF/XML metadata.

These exploratory rates test the consistency of folder labels only. They are
neither a clinical reference nor model predictions. No names, original folder
names, absolute times or identity hashes are returned.
"""
import re
import sys
import json
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
if (HERE.parent / "round100").is_dir():
    sys.path.insert(0, str(HERE.parent / "round100"))
from inspect_psg import (HERE as PREV, entries, parse_edf, read_scores, load_ranges,
                         TYPES, require)

GROUPS = ("lt5", "5to15", "15to30", "ge30")
BANDS = {(5,): 0, (5, 15): 1, (15, 30): 2, (30,): 3}


def bucket(events, seconds):
    return sum(events*3600 >= k*seconds for k in (5, 15, 30))


def analyze(folder, xml, seconds):
    tokens = tuple(map(int, re.findall(r"\d+", folder.split("/")[-2])))
    group = BANDS[tokens]
    stages, all_events = read_scores(xml)
    markers = sum(k.findtext("Name") == "SpO2 desaturation"
                  for k in ElementTree.fromstring(xml).findall(".//ScoredEvent"))
    ev = [t for t in all_events if t[0] in TYPES]
    require(set(stages) <= set(range(6)) | {9}, "Unexpected stage")
    def sleep(t):
        return 0 <= t < seconds and stages[int(t//30)] in (1, 2, 3, 4, 5)
    tst = sum(min(30, seconds-i*30) for i in range(len(stages)) if sleep(i*30))
    require(0 < tst <= seconds, "No overlap")
    counts = dict(all_xml=len(ev), onset_sleep=sum(sleep(a) for _, a, b, _ in ev),
                  middle_sleep=sum(sleep((a+b)/Decimal(2)) for _, a, b, _ in ev))
    return dict(folder_band=GROUPS[group], provisional_sleep_s=tst, desaturations=markers,
                counts=counts, band_check={k: GROUPS[bucket(n, tst)] for k, n in counts.items()})


def run(source=None, cache=None):
    specs = json.loads((PREV/"ranges.json").read_text(encoding="utf8"))
    groups = json.loads((PREV/"paired.json").read_text(encoding="utf8"))["sources"]
    subjects = set()
    starts = set()
    rows = []
    for i, (spec, group) in enumerate(zip(specs, groups, strict=True)):
        read = None
        if cache:
            def read(a, b):
                return (cache/f"probe_{i}_{a}_{b}").read_bytes()
        get = load_ranges(spec, source, read)
        edfs = {}
        for folder, xml, size, content in entries(spec, get):
            if not xml:
                hdr = parse_edf(content, size)
                require(folder not in edfs, "Multiple EDFs")
                edfs[folder] = hdr["seconds"]
                # Only cardinalities leave this process.
                for target, value in ((subjects, content[8:88]), (starts, content[168:184])):
                    if value.strip():
                        target.add(value.strip())
            else:
                seconds = edfs.pop(folder)
                ref = next(v for v in group["records"] if v["xml_sha256"] == sha256(content).hexdigest())
                require(ref["seconds"] == seconds, "Unexpected pairing")
                rows.append(dict(key=ref["key"], group=spec["role"], **analyze(folder, content, seconds)))
        require(not edfs, "Unmatched EDFs")
    return dict(pairs=len(rows), distinct_nonempty_edf_patient_fields=len(subjects),
                distinct_nonempty_edf_start_fields=len(starts), desaturations=sum(t["desaturations"] for t in rows),
                count_by_band={key: dict(Counter(x["folder_band"] for x in rows if x["group"] == key))
                               for key in ("CSA", "OSA")},
                matches={m: sum(x["band_check"][m] == x["folder_band"] for x in rows)
                         for m in ("all_xml", "onset_sleep", "middle_sleep")}, rows=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    opt = p.add_mutually_exclusive_group(required=True)
    opt.add_argument("--remote", action="store_true")
    opt.add_argument("--archives", type=Path)
    opts = p.parse_args()
    print(json.dumps(run(opts.archives), ensure_ascii=False, indent=2))

"""Inspect alternate flow signals against Nox A1s manual marker clocks in memory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import sys
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
CATALOG = HERE.parent
sys.path[:0] = [str(CATALOG / "round071"), str(CATALOG / "round083")]
from inspect_nox import byte_range, member
from read_legacy_nox_events import event_samples, read_blocks


def manual_intervals(data, prefix):
    conn = sqlite3.connect(":memory:")
    try:
        conn.deserialize(data)
        conn.execute("pragma query_only=1")
        conn.execute("pragma trusted_schema=off")
        timing = dict(conn.execute("select key, value from internal_property where key in ('RecordingStart','RecordingStop')"))
        markers = conn.execute(f"""
            select lower(m.type), m.starts_at, m.ends_at
            from {prefix}scoring_marker m join {prefix}scoring_key k on m.key_id=k.id
            where lower(k.type)='manual' and coalesce(m.is_deleted,0)=0 and m.ends_at>m.starts_at
        """)
        events = [(kind, int(a), int(b)) for kind,a,b in markers
                  if any(token in kind for token in ("apnea","apnoe","hypop"))]
        return int(timing["RecordingStart"]), int(timing["RecordingStop"]), events
    finally:
        conn.close()


def inspect_demo(row):
    url = row["url"]
    offset, size, directory = byte_range(url, "-65557")
    if size != row["archive_bytes"]:
        raise ValueError("Manufacturer ZIP size changed")
    names = ["nasal pressure.ndf", "thermistor.ndf", "thorax.ndf", "abdomen.ndf", "spo2.ndf", "data.ndb"]
    with zipfile.ZipFile(BytesIO(directory)) as archive:
        entries = {}
        for name in names:
            matches = [i for i in archive.infolist() if i.filename.rsplit("/",1)[-1].lower()==name]
            if len(matches)!=1:
                raise ValueError(f"Ambiguous or missing member: {name} ({len(matches)})")
            entries[name] = matches[0]
    with ThreadPoolExecutor(3) as pool:
        files = dict(zip(names, pool.map(lambda name: member(url, entries[name], offset), names)))
    db = files.pop("data.ndb")
    if sha256(db).hexdigest() != row["ndb_sha256"]:
        raise ValueError("Manufacturer score database changed")
    prefix = "temporary_" if "Severe" in row["label"] else ""
    anchor, stop, rows = manual_intervals(db, prefix)
    unique = sorted(set(rows))
    if not unique or not all(anchor <= a < b <= stop for _,a,b in unique):
        raise ValueError("Check the score time units or the manufacturer archive version.")
    valid = {}
    channels = {}
    for name, data in files.items():
        blocks = read_blocks(data)
        coverage = []
        for _,a,b in unique:
            samples = event_samples(blocks, a, b)
            ok = samples is not None and np.isfinite(samples).all()
            if ok and name == "spo2.ndf":
                ok = np.all((samples > 0) & (samples <= 100))
            elif ok:
                ok = np.ptp(samples) > 0
            coverage.append(bool(ok))
        valid[name] = np.array(coverage)
        channels[name] = dict(bytes=len(data),sha256=sha256(data).hexdigest(),crc32=f"{entries[name].CRC:08x}",
                              sample_rates_hz=sorted({b["hz"] for b in blocks}),
                              n_blocks=len(blocks),samples=sum(len(b["values"]) for b in blocks),
                              intervals_with_usable_native_samples=sum(coverage))
    other = valid["thorax.ndf"] & valid["abdomen.ndf"] & valid["spo2.ndf"]
    nasal = other & valid["nasal pressure.ndf"]
    thermal = other & valid["thermistor.ndf"]
    return dict(label=row["label"],url=url,archive_bytes=size,score_sha256=row["ndb_sha256"],
                score_table=prefix+"scoring_marker",manual_rows=len(rows),distinct_type_start_end=len(unique),
                nasal_four_channel_intervals=int(nasal.sum()),thermal_four_channel_intervals=int(thermal.sum()),
                same_intervals_both_options=int((nasal & thermal).sum()),channels=channels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = json.loads((CATALOG / "round071/nox_archives.json").read_bytes())
    demos = [inspect_demo(r) for r in rows if r["label"] in ("Demo recording - Mild AHI", "Demo recording - Severe AHI")]
    assert len(demos)==2
    result = {
        "scope": "Nox A1s demo data. Check that each marker fits within one native block per lead. Require finite samples, varying respiratory signals and 0 < SpO2 <= 100. No interpolation across gaps.",
        "interpretation": "Manual-key rows remain separate by archive and table. No final scorer selection, negative timeline, age, whole-night eligibility or AHI inferred.",
        "demos": demos,
    }
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf8")

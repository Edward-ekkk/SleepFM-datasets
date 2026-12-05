"""Rebuild all quality-eligible input starts, without filtering on target labels."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
OUTPUTS = HERE.parents[1]
DATA = OUTPUTS / "dataset_acquisition_20261129"
ARCHIVE = OUTPUTS / "overnight_20261205_0420"
RAW = DATA / "raw/isleeps_combined"
DS = DATA / "SleepFM/dataset"
CACHE = HERE / "private/pressure"
REF_HASH = "72eae47b1c62aad9fb1f709bb0c5f5753a26ca8430b418e6af03f743b51cc78f"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def jsonlines(path):
    with path.open(encoding="utf8") as stream:
        return list(map(json.loads, stream))


def references():
    book = RAW / "subject_description.xlsx"
    assert digest(book) == REF_HASH
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with ZipFile(book) as z:
        strings = ["".join(s.itertext()) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in sheet.iter(ns + "row"):
        cells = {}
        for cell in row.findall(ns + "c"):
            raw = cell.findtext(ns + "v")
            column = cell.get("r").rstrip("0123456789")
            cells[column] = strings[int(raw)] if cell.get("t") == "s" and raw is not None else raw
        rows.append(cells)
    key = next(c for c,v in rows[0].items() if v == "Annonymized_Name")
    metric = next(c for c,v in rows[0].items() if v == "AHI_1_B")
    out = {}
    for row in rows[1:]:
        rid = Path(row[key].strip()).stem
        assert rid not in out, rid
        raw = row.get(metric)
        try:
            value = float(raw)
        except (ValueError, TypeError):
            value = None
        out[rid] = value if value is not None and np.isfinite(value) and value >= 0 else None
    assert len(out) == 100 and sum(r.startswith("AN") for r in out) == 10
    return out


def roster():
    gate = load(ARCHIVE / "isleeps_extension/final_bound.json")
    ext = {r["record_id"]:r for r in gate["records"] if r["release_for_frozen_inference"]}
    pilot = {r["record_id"]:r for r in load(ARCHIVE / "isleeps/source_validation.json")["records"]}
    assert len(ext) == 83 and len(pilot) == 5 and not (ext.keys() & pilot.keys())
    assert all(r["fitted_nights_screened"] == 6173 and r["related_unfitted_visits_checked"] == 122 for r in ext.values())
    assert all(r["full_source_gate"]["SHHS_fitted"] == 6173 and r["full_source_gate"]["SHHS_related_other_visits"] == 122 for r in pilot.values())
    reg = {r["record_id"]:r for r in jsonlines(DS / "experiment_ready/registry.jsonl") if r["dataset_id"] == "isleeps_combined"}
    cat = {r["record_id"]:r for r in jsonlines(DS / "catalog/records_isleeps_combined.jsonl")}
    assert set(reg) == set(ext) | set(pilot)
    refs = references()
    result = []
    for rid in sorted(reg, key=lambda r:int(r[2:])):
        native = load(ARCHIVE / f"isleeps_extension/source/{rid}.json") if rid in ext else pilot[rid]
        assert reg[rid]["signal_npz_sha256"] == (ext[rid]["source_signal_sha256"] if rid in ext else pilot[rid]["signal_sha256"])
        result.append((rid,native,reg[rid],cat[rid]["full_signal_qc"],refs.get(rid)))
    return result


def prepare(item):
    import sys
    sys.path[:0] = [str(DATA / "scripts"), str(DS)]
    import qc_isleeps as qc
    from experiment_ready.common import strict_starts
    rid, native, record, full, ref = item
    edf = RAW / (rid+".edf")
    assert digest(edf) == (native.get("EDF_sha256") or native["edf_sha256"]), rid
    layout = qc.edf_layout(edf)
    n = int(layout["duration"])
    assert layout["duration"] == n
    thermal, _ = qc.extract32(edf,layout,qc.selected_channel_map(layout),n,full)
    pressure_idx = next(c["index"] for c in layout["channels"] if c["name"]=="Pressure Flow")
    pressure_flow, _ = qc.extract32(edf,layout,{"Flow":pressure_idx},n,full)
    pressure = thermal.copy()
    pressure[0] = pressure_flow[0]
    tvalid, _ = qc.signal_mask(thermal)
    pvalid, _ = qc.signal_mask(pressure)
    thermal,_ = qc.normalize(thermal,tvalid)
    pressure,_ = qc.normalize(pressure,pvalid)
    oldfile = DATA / record["signal_npz_path"]
    assert digest(oldfile) == record["signal_npz_sha256"]
    with np.load(oldfile,allow_pickle=False) as old:
        assert np.array_equal(old["x"],thermal) and np.array_equal(old["signal_valid_1s"],tvalid)
    ps,_=strict_starts(pvalid,pressure)
    ts,_=strict_starts(tvalid,thermal)
    assert len(ps) == native["counts"]["pressure"]["valid"] and len(ts) == native["counts"]["thermal"]["valid"]
    assert np.array_equal(ps,ts) and np.array_equal(thermal[1:,np.repeat(tvalid & pvalid,32)], pressure[1:,np.repeat(tvalid & pvalid,32)])
    if "normalized_pressure_sha256" in native:
        assert hashlib.sha256(pressure[0].astype("<f4").tobytes()).hexdigest() == native["normalized_pressure_sha256"]
    target = CACHE / (rid+".npz")
    tmp = target.with_suffix(".tmp")
    with tmp.open("wb") as f:
        np.savez(f,pressure=pressure[0],pressure_starts=ps,thermal_starts=ts)
    tmp.replace(target)
    return rid,len(ts),ref is not None


if __name__ == "__main__":
    items=roster()
    CACHE.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        for summary in pool.map(prepare,items):
            print(*summary,flush=True)

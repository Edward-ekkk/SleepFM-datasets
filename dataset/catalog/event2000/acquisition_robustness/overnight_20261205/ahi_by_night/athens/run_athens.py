"""Evaluate both released Athens waveform views with the fixed automatic AHI readout."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import numpy as np

SLEEP = {"REM", "NonREM1", "NonREM2", "NonREM3"}
UNKNOWN = {"NotScored", "Unscored", "Unknown"}
TYPES = {"ObstructiveApnea", "CentralApnea", "MixedApnea", "Hypopnea"}
MODES = ("Pressure", "Thermistor")


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".partial")
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    os.replace(tmp, path)


def grade(ahi):
    return int(np.searchsorted([5, 15, 30], ahi, side="right"))


def reference(base, reg, duration):
    original = [f for f in reg["source_files"] if f["source_path"].lower().endswith(".rml")]
    assert len(original) == 1
    source = original[0]
    payload = (base/"quarantine/PSG_AUDIO/objects"/(source["official_md5"]+".rml")).read_bytes()
    assert hashlib.md5(payload).hexdigest() == source["official_md5"] and hashlib.sha256(payload).hexdigest() == source["sha256"]
    doc = ET.fromstring(payload)
    staging = doc.findall(".//{*}UserStaging/{*}NeuroAdultAASMStaging")
    assert len(staging) == 1
    epochs = [(float(s.attrib["Start"]), s.attrib["Type"]) for s in staging[0].findall("{*}Stage")]
    assert epochs and all(0 <= at < duration and kind in SLEEP | UNKNOWN | {"Wake"} for at, kind in epochs)
    clock = np.array([s for s,_ in epochs] + [duration])
    assert np.all(np.diff(clock) > 0)
    seconds = Counter()
    seconds["before_first_stage"] = epochs[0][0]
    for (_,kind), dt in zip(epochs,np.diff(clock)):
        seconds[kind] += float(dt)
    tst = sum(seconds[s] for s in SLEEP)
    # Count individual original respiratory annotations. Never use the positive-window raster here.
    ev = [e for e in doc.findall(".//{*}Events/{*}Event") if e.get("Family") == "Respiratory" and e.get("Type") in TYPES]
    counts = Counter()
    seen = set()
    for e in ev:
        start = float(e.get("Start"))
        length = float(e.get("Duration"))
        assert length > 0 and 0 <= start < duration and start+length <= duration+.1
        idx = int(np.searchsorted(clock, start, side="right"))-1
        stage = epochs[idx][1] if idx >= 0 else "before_first_stage"
        key = (start, length, e.get("Type"), e.get("Machine"))
        if key in seen:
            counts["duplicate"] += 1
            continue
        seen.add(key)
        if e.get("Machine") is not None:
            counts["machine"] += 1
        else:
            counts["manual"] += 1
            counts["manual_in_sleep" if stage in SLEEP else "manual_outside_sleep"] += 1
            if length < 10:
                counts["manual_under_10s"] += 1
    # Export is scored PSG, sometimes the diagnostic portion of a split night.
    # Only use source-annotated PSG sleep in the reference denominator.
    values = {k:(c*3600/tst if tst else None) for k,c in (
        ("manual_ahi", counts["manual"]), ("sleep_onset_only_ahi",counts["manual_in_sleep"]),
        ("including_machine_ahi",counts["manual"]+counts["machine"]))}
    return dict(rml_sha256=source["sha256"], total_sleep_seconds=tst, stage_seconds=seconds,
                event_counts=counts, **values,
                automatic_ahi_or_summary_tags=sorted({e.tag.split("}")[-1] for e in doc.iter()
                    if any(t in e.tag.split("}")[-1].lower() for t in ("apneahypopneaindex","ahi","summary","totalsleep"))}))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base",type=Path,default=Path("/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130"))
    p.add_argument("--stage",choices=["refs","score"],required=True)
    p.add_argument("--limit",type=int,default=270)
    args = p.parse_args()
    base = args.base
    work = base/"ahi_external_20261205/athens"
    native = base/"overnight_20261205_0420/athens_native/run"
    dataset = base/"staging/dataset"
    roster = base/"overnight_20261205_0420/athens/roster.json"
    assert sha(roster) == "231cafaa134e759935be2b218e06989561943bef26a4467ece06cdd67748f81f"
    rows = load(roster)["records"]
    gates = {r["record_id"]:r for r in load(base/"private_dedup/athens_270_20261205_overnight/public_gate.json")["records"]}
    regs = {(r["record_id"],batch):r for batch in {r["batch"] for r in rows}
            for r in map(json.loads,(dataset/"experiment_ready"/batch/"registry.jsonl").read_bytes().splitlines())}
    model = None
    if args.stage == "score":
        sys.path.insert(0, str(work.parent))
        from frozen_night import FrozenNight
        model = FrozenNight()
    for i,r in enumerate(rows[:args.limit],1):
        rid = r["record_id"]
        reg = regs[rid, r["batch"]]
        gate = gates[rid]
        assert gate["release_for_frozen_inference"] and gate["fitted_nights_screened"] == 6173
        assert gate["additional_visits_of_training_people_screened"] == 122 and gate["fitted_and_extra_unresolved_waveform_alerts"] == 0
        assert gate["source_signal_sha256"] == r["source_signal_sha256"] == reg["signal_sha256"]
        assert reg["plan_sha256"] == r["source_plan_sha256"] == gate["plan_sha256"]
        assert hashlib.sha256(json.dumps(reg["source_files"],sort_keys=True,separators=(",",":")).encode()).hexdigest() == r["source_members_sha256"]
        receipts = native/"receipts"/rid
        private = native/"private"/rid
        scope = load(receipts/"scope.json")
        assert scope["source_members_sha256"] == r["source_members_sha256"]
        duration = scope["record_seconds"]
        if args.stage == "refs":
            dst = work/"refs"/(rid+".json")
            try:
                ref = reference(base, reg, duration)
            except Exception as e:
                ref = {"error":str(e), "exception":type(e).__name__}
            write(dst, ref)
            continue
        with np.load(private/"labels.npz",allow_pickle=False) as z:
            starts = z["starts"]
        assert np.array_equal(starts,np.arange(900,duration-900-80+1,10))
        for mode in MODES:
            dst = work/"scores"/(rid+"_"+mode+".json")
            exposure = load(receipts/(mode+".exposure.json"))
            assert exposure["source_members_sha256"] == r["source_members_sha256"]
            binding = dict(plan=exposure["view_plan_sha256"], x=exposure["normalized_four_channels_float32le_sha256"],
                           runner=sha(Path(__file__)), scorer=sha(work.parent/"frozen_night.py"))
            if dst.exists() and load(dst).get("binding") == binding:
                continue
            plan = private/(mode+".plan.npz")
            assert sha(plan) == binding["plan"]
            with np.load(plan,allow_pickle=False) as z:
                use = starts[z["valid"]]
            assert len(use) == exposure["strict_signal_valid_windows"]
            if mode == r["registered_flow"]:
                with np.load(dataset/reg["signal_path"],allow_pickle=False) as z:
                    x = z["x"]
            else:
                x = np.load(private/(mode+".npy"),mmap_mode="r",allow_pickle=False)
            assert hashlib.sha256(np.asarray(x,dtype="<f4").tobytes()).hexdigest() == binding["x"]
            result = model.score(x,use,duration)
            write(dst, dict(record_id=rid, view=mode, binding=binding, windows=len(use), **result))
        if i%10 == 0:
            print(i, "nights", flush=True)
    print("completed", args.stage, min(args.limit,len(rows)), flush=True)


if __name__ == "__main__":
    main()

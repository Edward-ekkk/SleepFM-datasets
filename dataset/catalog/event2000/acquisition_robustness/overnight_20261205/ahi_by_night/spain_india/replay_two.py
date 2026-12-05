"""Rebuild two paired nights from EDF and replay both frozen heads in a new process."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
import prepare_india as prep


def selection():
    pilot=set(prep.load(prep.ARCHIVE/"isleeps/protocol.json")["record_ids"])
    items=prep.roster()
    return [next(r for r in items if r[0] in pilot),next(r for r in items if r[0] not in pilot)]


def rebuild(cache_dir):
    prep.CACHE=cache_dir
    for item in selection():
        prep.prepare(item)


def replay():
    sys.path.insert(0,str(prep.HERE.parent))
    from frozen_night import FrozenNight,WEIGHTS,DECODERS
    previous=prep.load(prep.HERE/"private/india_predictions.json")
    assert len(previous["records"])==88 and previous["model_weights"]==WEIGHTS
    prior={r["record_id"]:r for r in previous["records"]}
    model=FrozenNight(model_root=prep.HERE/"private/model")
    fields=["predicted_cluster_count","predicted_event_count","predicted_sleep_seconds","observed_seconds","predicted_ahi","original_grade"]
    sensors=["pressure","thermal"]
    counts={s:{f:0 for f in fields} for s in sensors}
    with TemporaryDirectory(dir=prep.HERE/"private",prefix="two_night_replay_") as temporary:
        cache=Path(temporary)
        subprocess.run(["py","-3.13",str(Path(__file__).resolve()),"--rebuild",str(cache)],check=True)
        for rid,native,reg,_,_ in selection():
            source=prep.DATA/reg["signal_npz_path"]
            assert prep.digest(source)==reg["signal_npz_sha256"]
            with np.load(source,allow_pickle=False) as archived:
                x=archived["x"]
            snapshots={}
            with np.load(cache/(rid+".npz"),allow_pickle=False) as rebuilt:
                for sensor in sensors:
                    signal=x.copy()
                    if sensor=="pressure":
                        signal[0]=rebuilt["pressure"]
                    starts=rebuilt[sensor+"_starts"]
                    assert len(starts)==native["counts"][sensor]["valid"]
                    snapshots[sensor]=model.score(signal,starts,signal.shape[1]//32)
            for sensor,point in snapshots.items():
                assert point["status"]==prior[rid][sensor]["status"]=="SUCCESS"
                for field in fields:
                    assert point[field]==prior[rid][sensor][field],(sensor,field)
                    counts[sensor][field]+=1
    report=dict(status="PASS",night_count=2,paired_night_sensor_runs=4,selection="Lowest-numbered released EDF in the five-night pilot and, separately, in the 95-ID extension. Fixed independently of labels and prediction results.",
                raw_input="Original EDF bytes and native four-channel payload verified against existing release hashes; pressure and QC starts rebuilt into an empty temporary directory in the original signal-reader interpreter.",
                predictions="Fresh GPU inference for respiratory and sleep heads; scores joined only at the final audit stage to the existing 88-night run.",
                frozen_weights_sha256=WEIGHTS,frozen_decoders_sha256=DECODERS,
                frozen_runner_sha256=prep.digest(prep.HERE.parent/"frozen_night.py"),
                main_run_sha256=prep.digest(prep.HERE/"private/india_predictions.json"),
                exact_matches_by_sensor_and_field=counts)
    path=prep.HERE/"india_two_night_replay.json"
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print("Two nights, four independent sensor runs, six fields per run exactly match.",flush=True)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--rebuild":
        rebuild(Path(sys.argv[2]))
    else:
        replay()

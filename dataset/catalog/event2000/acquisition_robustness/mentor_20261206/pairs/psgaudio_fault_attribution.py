"""Count paired and single-view known contexts intersecting original RML failure intervals."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

root=Path(sys.argv[1])
out=root/"teacher_briefing_20261206/psg_audio_pair"
results=[]
configs=[("event2000_psgaudio_b006","00001611-100507"),("event2000_psgaudio_b005","00001693-100507")]
for batch,rid in configs:
    q=root/"staging/dataset/experiment_ready"/batch/"native_source_validation.jsonl"
    audit=next(r for r in map(json.loads,q.open()) if r["record_id"]==rid)
    path=out/"inputs"/(rid+".npz")
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads(path.with_suffix(".json").read_bytes())["input_npz_sha256"]
    with np.load(path,allow_pickle=False) as z:
        onset=z["geometric_starts"];y=z["targets"];pres=z["pressure_valid"];therm=z["thermal_valid"]
    record={"record_id":rid}
    for label,ok,other in [("TFlow",therm,pres),("CanFlow",pres,therm)]:
        flags=[(float(f["onset"]),min(float(f["end"]),audit["duration_seconds"])) for f in audit["device_channel_failure_intervals"] if f["original_channel_label"]==label]
        over=np.zeros(len(onset),bool)
        for lo,hi in flags:
            over|=(onset<hi)&(onset+80>lo)
        assert not (over&ok).any()
        lost=~ok&other&(y>=0)
        record[label]={"device_flags":len(flags),"other_view_known_but_unavailable_in_this_view":int(lost.sum()),
                       "lost_intersecting_this_sensor_flag":int((lost&over).sum()),"lost_positive_total":int((lost&(y==1)).sum()),
                       "lost_positive_intersecting_this_sensor_flag":int((lost&over&(y==1)).sum())}
    results.append(record)
report={"scope":"Counts of known, other-view-valid complete 80 s contexts intersecting original device failure flags for the chosen flow; overlap does not identify physical root cause.","records":results}
(out/"paired_failure_exposure.json").write_text(json.dumps(report,indent=2)+"\n")
print(results)

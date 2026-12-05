"""Private per-night paired AHI results for all admitted iSLEEPS EDFs."""
from pathlib import Path
import sys
import numpy as np

from prepare_india import HERE, DATA, CACHE, digest, roster
import json
sys.path.insert(0,str(HERE.parent))
from frozen_night import FrozenNight, WEIGHTS


def main():
    output = HERE/"private/india_predictions.json"
    model = FrozenNight(model_root=HERE/"private/model")
    plan = roster()
    results = []
    for rid, native, registry, _, official in plan:
        signal_file = DATA/registry["signal_npz_path"]
        assert digest(signal_file)==registry["signal_npz_sha256"]
        with np.load(signal_file,allow_pickle=False) as z:
            x=z["x"]
        with np.load(CACHE/(rid+".npz"),allow_pickle=False) as z:
            n=x.shape[1]//32
            t=model.score(x,z["thermal_starts"],n)
            x[0]=z["pressure"]
            p=model.score(x,z["pressure_starts"],n)
        assert t["observed_seconds"]==10*native["counts"]["thermal"]["valid"]
        assert p["observed_seconds"]==10*native["counts"]["pressure"]["valid"]
        results.append(dict(record_id=rid,reference_ahi=official,thermal=t,pressure=p))
        temp=output.with_suffix(".tmp")
        temp.write_text(json.dumps({"model_weights":WEIGHTS,"records":results},allow_nan=False),encoding="utf8")
        temp.replace(output)
        print(len(results),rid,t["status"],p["status"],flush=True)


if __name__=="__main__":
    main()

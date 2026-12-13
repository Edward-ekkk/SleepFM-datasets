"""Read original times and changes in capacitance or resistance from the authors' workbook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from openpyxl import load_workbook


def read_traces(path):
    """Return original (seconds, relative sensor change in percent) pairs for each condition."""
    spec = {
        "Figure 8a": {"nostril_pressure": (1,2), "nostril_temperature": (4,5)},
        "Figure S16": {
            "thermal_18C": (2,3), "thermal_room": (2,4), "thermal_40C": (2,5),
            "pressure_18C": (7,8), "pressure_room": (7,9), "pressure_40C": (7,10),
        },
    }
    output = {}
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        for sheet, fields in spec.items():
            for key in fields:
                output[key] = []
            for row in book[sheet].values:
                for key,(time_col,value_col) in fields.items():
                    t, v = row[time_col], row[value_col]
                    if isinstance(t,(int,float)) and isinstance(v,(int,float)):
                        output[key].append((t,v))
    finally:
        book.close()
    return output


def summarize(traces):
    result = {}
    for k, points in traces.items():
        times = [t for t,_ in points]
        deltas = [b-a for a,b in zip(times,times[1:])]
        result[k] = dict(samples=len(times),first_s=times[0],last_s=times[-1],
                         nonpositive_steps=sum(dt<=0 for dt in deltas),median_step_s=median(deltas),
                         minimum_response_pct=min(v for _,v in points),maximum_response_pct=max(v for _,v in points))
    a=[t for t,_ in traces["nostril_pressure"]]
    b=[t for t,_ in traces["nostril_temperature"]]
    return dict(channels=result,same_row_timestamps_in_figure_8a=a==b,
                first_pressure_minus_first_thermal_s=a[0]-b[0],
                overlapping_range_s=[max(min(a),min(b)),min(max(a),max(b))])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("workbook",type=Path)
    args=ap.parse_args()
    result=summarize(read_traces(args.workbook))
    result["source_sha256"]=sha256(args.workbook.read_bytes()).hexdigest()
    print(json.dumps(result,indent=2))

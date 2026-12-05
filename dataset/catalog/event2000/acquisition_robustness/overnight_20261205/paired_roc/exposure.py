"""Reconcile center-specific ROC, frozen counts and known positive whole-night denominators."""
import argparse,json
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
def digest(p):return sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())

def run(spain,athens,india,out):
    protocol=read(HERE/"protocol.json")
    assert digest(spain)==protocol["public_results_sha256"]["Spain"]
    assert digest(athens)=="d600c9775532e9ba7e59babe1ff33a1c780ff8367684b8c158535faf762a87a9"
    assert digest(india)=="0bd3b673de3d5abd064b1de170cc91341606aca22c2009335fb1d6727020c14d"
    s,g,i=map(read,(spain,athens,india));output={}
    for k in ("Spain","Greece","India"):
        a=read(HERE/(k+".json"))
        assert a["analysis_sha256"]==digest(HERE/"compare.py") and a["protocol_sha256"]==digest(HERE/"protocol.json")
        assert a["public_results_sha256"]==protocol["public_results_sha256"][k]
        native={}
        for sensor,key in [("pressure","Pressure"),("thermal","Thermistor")]:
            fixed=a["fixed_threshold"][sensor]
            assert fixed["tp"]+fixed["fn"]==a["matched_positive"] and fixed["tn"]+fixed["fp"]==a["matched_negative"]
            if k=="Spain":
                for row in s["records"]:
                    assert row[sensor+"_valid_windows"]==row["both_valid_windows"]
                    assert row[sensor+"_known_positive_windows"]==row["both_known_positive_windows"]
                c=s["coverage"];allpos=c["known_positive_centers_before_quality"];available=c[sensor+"_known_positive_windows"]
                tp=s["common_window_metrics"][sensor]["tp"];assert tp==fixed["tp"]
            elif k=="Greece":
                c=g["populations"]["same_nights_both_released_assessed"][key]
                allpos=c["known_positive"];available=c["able_to_output_known_positive"];tp=c["detected"]
                assert c["scored_or_released_empty"]==270
            else:
                c=i["totals"];allpos=c["all_positive"];available=c["emitted_positive"];tp=i["sensors"][sensor]["tp"]
                assert sum(r["all_positive"] for r in i["records"])==allpos and tp==fixed["tp"]
            assert 0<=tp<=available<=allpos
            native[sensor]=dict(known_positive=allpos,eligible_positive=available,detected=tp,
                                positive_coverage=available/allpos,actual_capture=tp/allpos)
        assert native["pressure"]["known_positive"]==native["thermal"]["known_positive"]
        output[k]=dict(registered=a["roster"],common_scorable=a["matched_scored_persons"],native_reference_nights=83 if k=="India" else a["roster"],
                       matched_negative=a["matched_negative"],matched_positive=a["matched_positive"],
                       frozen_common=a["fixed_threshold"],roc=a["matched_fpr"],frozen_native=native)
    out.write_bytes((json.dumps(output,indent=2,allow_nan=False)+"\n").encode())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("spain_paired","athens_native","india_coverage","output"):p.add_argument(k,type=Path)
    a=p.parse_args();run(a.spain_paired,a.athens_native,a.india_coverage,a.output)

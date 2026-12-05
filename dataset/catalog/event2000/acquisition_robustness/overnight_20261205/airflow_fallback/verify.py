"""Verify each policy independently from released native single- and common-window counts."""
import argparse,json
from hashlib import sha256
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
def indexed(rows):return {r["record_id"]:r for r in rows}
def interval(v):return np.quantile(v,[.025,.975]).tolist()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("fallback","native","common","spain","india","output"):p.add_argument(k,type=Path)
    a=p.parse_args();protocol=read(HERE/"protocol.json")
    assert digest(a.native)==protocol["athens_native_sha256"] and digest(a.common)=="1a6c7d0ae612ce8ba744328e9caa08372c4fbe19dd5996a7728bfd1bc79d9972"
    assert digest(a.spain)=="cdc67dfdc8d3515653be3a475f69d847e5cfad51087a54f7ea4188a165dfb943" and digest(a.india)=="9313df830cef728b604cab89d3e62a8764fd3195e3e81deac65fa2a29c889022"
    f=read(a.fallback);assert digest(HERE/"evaluate.py")==f["code_sha256"] and digest(HERE/"protocol.json")==f["protocol_sha256"]
    native=indexed(read(a.native)["records"]);common=indexed(read(a.common)["records"]);rows=f["records"]
    assert len(rows)==len(native)==270 and len(common)==245 and {r["record_id"] for r in rows}==set(native)
    for night in rows:
        rid=night["record_id"];r=native[rid]
        assert night["source_person_key"]==r["person_group_id"]
        assert (rid in common)==bool(r["both_views_common_known"])
        for m,b in (("Pressure","Thermistor"),("Thermistor","Pressure")):
            v=night["policies"][m];part=common.get(rid,{}).get("modes",{}).get(b,{})
            for k,h in [("tp","native_true_positives"),("fp","native_false_positives")]:
                single=r["views"][m]["outcome"]["metrics"][k];other=r["views"][b]["outcome"]["metrics"][k]
                assert single+other-part.get(h,0)==v[k]
            pos=sum(r["views"][s]["exposure"]["strict_known_positive"] for s in (m,b))-r["both_views_common_positive"]
            known=sum(r["views"][s]["exposure"]["strict_known_windows"] for s in (m,b))-r["both_views_common_known"]
            assert v["eligible_positive"]==pos and v["eligible_negative"]==known-pos
            assert v["all_positive"]==v["unavailable_positive"]+v["fn_on_output"]+v["tp"]
            assert v["all_negative"]==v["unavailable_negative"]+v["tn_on_output"]+v["fp"]
            assert v["eligible_positive"]+v["unavailable_positive"]+v["all_negative"]+v["unknown"]==v["geometric"]
    # A backup adds no predictions where native-eligible sets coincide per record.
    spain=read(a.spain)["records"]
    for r in spain:
        assert r["pressure_valid_windows"]==r["both_valid_windows"]==r["thermal_valid_windows"] and r["status"]=="scored"
    india=read(a.india)["records"];scored=[r for r in india if r["status"]=="scored"]
    for r in scored:
        q=r["same_clock_counts"]
        assert q["pressure_only"]["valid"]==q["thermal_only"]["valid"]==0
    assert len(spain)==32 and len(scored)==83 and len(india)==95
    n=len(rows);rng=np.random.default_rng(28512);w=rng.multinomial(n,np.full(n,1/n),size=5000);out={}
    for m in ("Pressure","Thermistor"):
        pp=[r["policies"][m] for r in rows];ss=[r["single"][m] for r in rows]
        vec=lambda key,items:np.array([v[key] for v in items],dtype="i8")
        dt=vec("tp",pp)-vec("tp",ss);df=vec("fp",pp)-vec("fp",ss);allp=vec("all_positive",pp)
        assert (dt>=0).all() and (df>=0).all()
        weighted_tp=w@dt;weighted_fp=w@df
        t=f["totals"]["policies"][m];s=f["totals"]["single"][m]
        for k in t:assert t[k]==sum(v[k] for v in pp)
        for k in s:assert s[k]==sum(v[k] for v in ss)
        out[m]=dict(all_known_positive_capture=t["tp"]/t["all_positive"],positive_coverage=t["eligible_positive"]/t["all_positive"],
                    conditional_recall=t["tp"]/t["eligible_positive"],precision=t["tp"]/(t["tp"]+t["fp"]),
                    added_tp=int(dt.sum()),added_fp=int(df.sum()),added_capture_pp=100*dt.sum()/allp.sum(),
                    added_capture_pp_interval=interval(100*weighted_tp/(w@allp)),backup_call_precision=dt.sum()/(dt+df).sum(),
                    backup_precision_interval=interval(weighted_tp/(weighted_tp+weighted_fp)),nights_with_extra_tp=int((dt>0).sum()),
                    nights_with_extra_fp=int((df>0).sum()))
    out=dict(fallback_sha256=digest(a.fallback),verification="All 270 policies reproduced per night by subtraction of released intersection counts from original single-view outcomes",
             policies=out,bootstrap_unit="270 unique source persons",draws=5000,seed=28512,other_centers=dict(Spain_scored_equal_masks=32,India_nonpilot_scored_equal_masks=83,India_source_held=12))
    a.output.write_bytes((json.dumps(out,indent=2,allow_nan=False)+"\n").encode());print(json.dumps(out),flush=True)
if __name__=="__main__":main()

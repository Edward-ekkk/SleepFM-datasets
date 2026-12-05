"""Validate all public nightly counts; estimate descriptive, person-clustered uncertainty."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,json
from hashlib import sha256
import numpy as np

HERE=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def run(results,roster,out):
    d=read(results);r=read(roster)["records"];assert sha256(roster.read_bytes()).hexdigest()==read(HERE/"protocol.json")["parent_hashes"]["roster.json"]
    people={x["record_id"]:x["person_group_id"] for x in r}; keys=sorted(set(people.values()))
    assert len(d["records"])==len({n["record_id"] for n in d["records"]})==len(people)==270
    assert {n["record_id"] for n in d["records"]}==set(people)
    bands=["ge4","3_to_lt4","lt3","unknown"];fields=["all_native","paired","pressure_tp","thermal_tp","pressure_only_tp","thermal_only_tp"]
    counts=np.zeros((len(keys),len(bands),len(fields)),dtype="i8");nights=Counter();all_counts=Counter()
    for row in d["records"]:
        nightly=defaultdict(Counter)
        for label,v in row["oxygen_by_arousal"].items():
            band,flag=label.split("/"); assert flag in ("yes","no_tag","unknown")
            assert v["pressure_tp"]-v["pressure_only_tp"]==v["thermal_tp"]-v["thermal_only_tp"]>=0
            assert 0<=v["thermal_tp"]+v["pressure_only_tp"]<=v["paired"]<=v["all_native"]
            assert row["outcome"]=="SCORED" or v["paired"]==0
            nightly[band].update(v);all_counts.update(v)
        for band,c in nightly.items():
            nights[band]+=int(c["paired"]>0);counts[keys.index(people[row["record_id"]]),bands.index(band)]+=[c[k] for k in fields]
    assert all_counts==d["all_hypopnea_only"]
    rng=np.random.default_rng(27842);draws=5000
    weights=rng.multinomial(len(keys),np.full(len(keys),1/len(keys)),size=draws)
    delta={};summ={}
    def ci(x):return np.quantile(x,[.025,.975]).tolist()
    for i,b in enumerate(bands):
        native,paired,p,t,po,to=map(int,counts[:,i].sum(axis=0))
        assert [native,paired,p,t,po,to]==[d["oxygen"][b][k] for k in fields]
        summary=dict(all_native=native,paired=paired,paired_contributing_nights=nights[b],coverage=paired/native,pressure_recall=p/paired,thermal_recall=t/paired,delta_pp=100*(p-t)/paired)
        if b!="unknown":
            totals=weights@counts[:,i];assert (totals[:,1]>0).all()
            delta[b]=100*(totals[:,2]-totals[:,3])/totals[:,1]
            summary["delta_pp_person_percentile_95"]=ci(delta[b])
        summ[b]=summary
    contrast=summ["lt3"]["delta_pp"]-summ["ge4"]["delta_pp"]
    out.write_bytes((json.dumps(dict(source_results_sha256=sha256(results.read_bytes()).hexdigest(),
        unit="all frozen source person keys, jointly resampled",source_person_keys=len(keys),seed=27842,draws=draws,
        oxygen=summ,exploratory_contrast_lt3_minus_ge4_pp=contrast,exploratory_contrast_interval=ci(delta["lt3"]-delta["ge4"])),indent=2)+"\n").encode())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("results","roster","out"):p.add_argument(k,type=Path)
    a=p.parse_args();run(a.results,a.roster,a.out)

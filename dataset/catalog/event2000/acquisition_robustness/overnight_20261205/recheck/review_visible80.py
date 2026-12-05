"""Reconcile every leaf with the frozen plan and inspect every single-lead alarm at raw resolution."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import multiprocessing
import os
for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):os.environ[name]="1"
import numpy as np

def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def import_screen(p):
    spec=importlib.util.spec_from_file_location("frozen_visible80",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def inspect_candidate(x,t,at):
    q=mod.info[t];n=mod.M;fs=mod.F
    a=max(0,(at-mod.RADIUS)*fs);b=min(x.shape[1],(at+mod.L+mod.RADIUS)*fs)
    z=np.asarray(x[[0,2,3],a:b],dtype="f8")
    if z.shape[1]<n:return None
    scores=[]
    for lead,row in enumerate(z):
        good=np.isfinite(row);v=np.where(good,row,0.);v-=v.mean()
        p=np.r_[0.,np.cumsum(v)];p2=np.r_[0.,np.cumsum(v*v)]
        den=np.sqrt(np.maximum(0,p2[n:]-p2[:-n]-(p[n:]-p[:-n])**2/n))
        score=np.full(len(den),-1.)
        np.divide(np.abs(np.correlate(v,mod.N[t,lead],mode="valid")),den,out=score,where=mod.full(good,n)&(den>1e-10))
        scores.append(score)
    curves=np.stack(scores);order=np.sort(curves,axis=0)
    mask=(order[-2]>=0)&(order[-1]>=.95)
    if not mask.any():return None
    where=np.flatnonzero(mask);ix=where[np.argmax(order[-1,where])]
    return (t,a+int(ix)-q["start"]*fs,int(np.argmax(curves[:,ix])),
            float(order[-1,ix]),float(order[-2,ix]),float(order[-2,where].max()))

def inspect_ref(job):
    idx,wanted=job;i,r,role=refs[idx]
    br=read(cache/"baseline_cache"/f"{i:06d}.json")
    reader.source_stat(r);x=reader.verified_memory_array(r,br)
    with np.load(br["features_path"],allow_pickle=False) as f:peaks=mod.all_coarse(f["features_1Hz"][1])
    listed=defaultdict(list)
    for t,at in peaks:
        j=mod.info[t]["query"]
        if j in wanted:
            hit=inspect_candidate(x,t,at)
            if hit is not None:listed[j].append(hit)
    reader.source_stat(r)
    assert {j:len(v) for j,v in listed.items()}==wanted
    return role,{j:summarize_hits(v) for j,v in listed.items()}

def summarize_hits(hits):
    leads=Counter(v[2] for v in hits);templates=Counter(v[0] for v in hits)
    second=max(v[5] for v in hits)
    by_delay=sorted(hits,key=lambda v:v[1])
    consistent=any(a[0]!=b[0] and abs(a[1]-b[1])<=mod.F for i,a in enumerate(by_delay) for b in by_delay[i+1:] if b[1]-a[1]<=mod.F)
    return {"alarms":len(hits),"leads":dict(leads),"templates":dict(templates),
            "max_first":max(v[3] for v in hits),"max_second_at_best_first":max(v[4] for v in hits),
            "max_second_any_weak_shift":second,"two_templates_within_one_second_lag":int(consistent),
            "two_leads_at_least_0_90":sum(v[5]>=.90 for v in hits),
            "two_leads_at_least_0_95":sum(v[5]>=.95 for v in hits),
            "two_leads_at_least_0_98":sum(v[5]>=.98 for v in hits)}

def run_scope(scope,a):
    global refs,cache,reader
    refs,cache,run,reader,plan=mod.sources(scope);directory=mod.out/scope
    resultfile=directory/"result.json";summary=read(resultfile)
    assert not summary["errors_by_role"] and summary["resolved_reference_views"]==len(refs)
    assert summary["scope_plan_sha256"]==plan and summary["template_set_sha256"]==mod.template_hash
    controls_sha=sha(mod.out/"controls.json")
    bound=canonical(dict(templates=mod.template_hash,query_plan=mod.base.QUERY_SHA,scope=scope,baseline_run=run,baseline_plan=plan,code=sha(a.screen),controls=controls_sha))
    assert summary["controls_sha256"]==controls_sha and summary["code_sha256"]==sha(a.screen)
    groups=defaultdict(lambda:{"views":0,"no_usable_chest_envelope":0,"per_query":[Counter() for _ in mod.queries]})
    leaves=[];order=[];todos=[]
    for k,(i,r,role) in enumerate(refs):
        path=directory/"receipts"/f"{i:05d}.json";d=read(path)
        assert d["ordinal"]==i and d["reference_key"]==r["record_key"] and d["reference_role"]==role and d["bound"]==bound and d["status"]=="complete"
        assert sha(cache/"baseline_cache"/f"{i:06d}.json")==d["baseline_receipt_sha256"] and len(d["records"])==5
        leaves.append([i,sha(path)]);order.append(r["record_key"])
        grp=groups[role];grp["views"]+=1;grp["no_usable_chest_envelope"]+=int(d["finite_thor_envelope_80s_start_count"]==0)
        need={}
        for j,item in enumerate(d["records"]):
            for key in ("coarse","single_review","two_lead_gt995","noncomparable"):grp["per_query"][j][key]+=item[key]
            grp["per_query"][j]["repeated_same_lag"]+=int(item["repeated_consistent_two_lead"])
            if item["single_review"]:need[j]=item["single_review"]
        if need:todos.append((k,need))
    assert canonical(leaves)==summary["receipt_aggregate_sha256"] and len(order)==len(set(order))
    matched=defaultdict(dict)
    with ProcessPoolExecutor(a.workers,mp_context=multiprocessing.get_context("fork")) as pool:
        for role,row in pool.map(inspect_ref,todos,chunksize=2):
            for j,detail in row.items():
                rec=matched[role].setdefault(j,{"references":0,"lead_counts":Counter(),"template_counts":Counter(),"max_first":0.,"max_second_at_best_first":0.,"max_second_any_weak_shift":0.})
                rec["references"]+=1;rec["lead_counts"].update(detail["leads"]);rec["template_counts"].update(detail["templates"])
                for f in ("alarms","two_leads_at_least_0_90","two_leads_at_least_0_95","two_leads_at_least_0_98","two_templates_within_one_second_lag"):rec[f]=rec.get(f,0)+detail[f]
                for f in ("max_first","max_second_at_best_first","max_second_any_weak_shift"):rec[f]=max(rec[f],detail[f])
    assert sum(v["alarms"] for group in matched.values() for v in group.values())==sum(r["single_review"] for r in summary["records"])
    return {"scope":scope,"screen_summary_sha256":sha(resultfile),"actual_numeric_views":len(refs),"source_receipts_sha256":canonical(leaves),
            "source_order_sha256":canonical(order),"bound":bound,"groups":groups,"raw_alarm_replay_by_role_and_query_index":matched}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--screen",required=True,type=Path);p.add_argument("--output",required=True,type=Path);p.add_argument("--workers",type=int,default=4)
    a=p.parse_args();assert 1<=a.workers<=16
    mod=import_screen(a.screen)
    results={scope:run_scope(scope,a) for scope in ("shhs","linked")}
    status={"receipt_reconciliation":"COMPLETE","training_manifest_sha256":mod.base.TRAIN_SHA,
            "query_order":[q["record_key"] for q in mod.queries],"lead_order":["airflow","thoracic effort","abdominal effort"],
            "fitted_nights":6173,"fitted_source_people":4316,"canonical_related_visits":122,"scopes":results}
    a.output.write_text(json.dumps(status,indent=2,allow_nan=False)+"\n")
    print("Verified both scopes and every single-lead alarm.",flush=True)

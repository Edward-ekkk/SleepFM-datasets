"""Cache verified source stage integrals and frozen two-head outputs on the private Athens host."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import numpy as np


BASE = Path("/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130")
LAST = BASE/"ahi_external_20261205"
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(LAST), str(LAST/"athens")]
from frozen_night import FrozenNight, THRESHOLD
from run_athens import MODES, SLEEP, TYPES, UNKNOWN, grade, load, sha


class StageClock:
    def __init__(self, base, reg, duration, baseline, legacy):
        src, = [f for f in reg["source_files"] if f["source_path"].lower().endswith(".rml")]
        raw = (base/"quarantine/PSG_AUDIO/objects"/(src["official_md5"]+".rml")).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==src["sha256"]==baseline["rml_sha256"]
        doc = ET.fromstring(raw)
        tree, = doc.findall(".//{*}UserStaging/{*}NeuroAdultAASMStaging")
        stages = [(float(e.attrib["Start"]),e.attrib["Type"]) for e in tree.findall("{*}Stage")]
        if stages[0][0] > 0:
            stages.insert(0,(0.,'Unknown'))
        starts = np.array([at for at,_ in stages]+[duration])
        self.edges = starts
        assert starts[0]==0 and np.all(np.diff(starts)>0) and all(kind in SLEEP|UNKNOWN|{'Wake'} for _,kind in stages)
        self.sleep = np.array([kind in SLEEP for _,kind in stages])
        self.known = np.array([kind not in UNKNOWN for _,kind in stages])
        self.sleep_cum = np.r_[0.,np.cumsum(np.diff(starts)*self.sleep)]
        self.known_cum = np.r_[0.,np.cumsum(np.diff(starts)*self.known)]
        self.tst = self.sleep_cum[-1]
        assert abs(self.tst-baseline['total_sleep_seconds'])<1e-5
        types = TYPES | ({'ObstructiveHypopnea','CentralHypopnea','Apnea'} if legacy else set())
        seen = set()
        for e in doc.findall(".//{*}Events/{*}Event"):
            if e.get('Family')!='Respiratory' or e.get('Type') not in types or e.get('Machine') is not None:
                continue
            seen.add((float(e.attrib['Start']),float(e.attrib['Duration']),e.attrib['Type']))
        spans = sorted(seen)
        self.onsets = np.array([at for at,_,_ in spans], dtype='f8')
        self.ends = np.array([at+d for at,d,_ in spans], dtype='f8')
        assert len(seen)==baseline['event_counts'].get('manual',0)
        assert self.tst>0 and np.isclose(len(self.onsets)*3600/self.tst,baseline['manual_ahi'])

    def integral(self, t, which):
        t = np.asarray(t,dtype='f8')
        assert np.all((t>=0) & (t<=self.edges[-1]))
        place = np.minimum(np.searchsorted(self.edges,t,side='right')-1,len(self.sleep)-1)
        active,cum = (self.sleep,self.sleep_cum) if which=='sleep' else (self.known,self.known_cum)
        return cum[place]+active[place]*(t-self.edges[place])


def run_view(out, model, clock, x, starts, duration, previous, fixed, legacy):
    fields=('status','predicted_event_count','predicted_sleep_seconds','original_grade','predicted_ahi','observed_seconds')
    original = model.point_prediction
    def capture(centers, respiratory, sleep, seconds, threshold):
        replay=original(centers,respiratory,sleep,seconds,threshold)
        assert all(replay[f]==previous[f] for f in fields),'Automatic night replay differs'
        return respiratory,sleep
    model.point_prediction = capture
    try: resp,sleep = model.score(x,starts,duration)
    finally: model.point_prediction = original
    left=starts+40;right=starts+50
    manual_s=clock.integral(right,'sleep')-clock.integral(left,'sleep')
    known_s=clock.integral(right,'known')-clock.integral(left,'known')
    assert np.all((0<=manual_s)&(manual_s<=known_s+1e-8)&(known_s<=10.00000001))
    with out.with_suffix('.pending').open('wb') as f:
        np.savez_compressed(f,starts=starts,resp=resp,sleep=sleep,manual_s=manual_s,known_s=known_s,
                            onsets=clock.onsets,ends=clock.ends,ref_tst=clock.tst,duration=duration,
                            edges=clock.edges,stage_sleep=clock.sleep,stage_known=clock.known,
                            fixed=fixed,legacy=legacy,auto_count=previous['predicted_cluster_count'],
                            auto_tst=previous['predicted_sleep_seconds'],auto_grade=previous['original_grade'] if previous['original_grade'] is not None else -1)
    os.replace(out.with_suffix('.pending'),out)


def v3(model, limit):
    dst=HERE/'private_v3'; dst.mkdir(exist_ok=True)
    old=LAST/'athens';ds=BASE/'staging/dataset'; exp=ds/'experiment_ready'
    native=BASE/'overnight_20261205_0420/athens_native/run'
    roster=BASE/'overnight_20261205_0420/athens/roster.json'
    assert sha(roster)=='231cafaa134e759935be2b218e06989561943bef26a4467ece06cdd67748f81f'
    rows=load(roster)['records']
    reg={(r['record_id'],batch):r for batch in {r['batch'] for r in rows} for r in map(__import__('json').loads,(exp/batch/'registry.jsonl').read_bytes().splitlines())}
    for i,r in enumerate(rows[:limit],1):
        rid=r['record_id'];regrow=reg[(rid,r['batch'])]
        pn=[dst/(rid+'_'+m+'.npz') for m in MODES]
        if all(f.exists() for f in pn):continue
        receipts=native/'receipts'/rid; private=native/'private'/rid
        scope=load(receipts/'scope.json');dur=scope['record_seconds']
        assert scope['source_members_sha256']==r['source_members_sha256']
        prev={m:load(old/'scores'/(rid+'_'+m+'.json')) for m in MODES}
        fixed=all(s['status']=='SUCCESS' for s in prev.values())
        ck=StageClock(BASE,regrow,dur,load(old/'refs'/(rid+'.json')),False)
        with np.load(private/'labels.npz',allow_pickle=False) as lab:starts=lab['starts']
        assert np.array_equal(starts,np.arange(900,dur-900-80+1,10))
        for m,out in zip(MODES,pn):
            if out.exists(): continue
            proof=load(receipts/(m+'.exposure.json'))
            p=private/(m+'.plan.npz')
            assert sha(p)==proof['view_plan_sha256']==prev[m]['binding']['plan']
            with np.load(p,allow_pickle=False) as pl: s=starts[pl['valid']]
            if m==r['registered_flow']:
                with np.load(ds/regrow['signal_path'],allow_pickle=False) as sig:x=sig['x']
            else:x=np.load(private/(m+'.npy'),allow_pickle=False,mmap_mode='r')
            assert hashlib.sha256(np.ascontiguousarray(x,dtype='<f4')).hexdigest()==proof['normalized_four_channels_float32le_sha256']==prev[m]['binding']['x']
            run_view(out,model,ck,x,s,dur,prev[m],fixed,False)
        if i%30==0:print('V3',i,flush=True)


def v1(model):
    dst=HERE/'private_legacy';dst.mkdir(exist_ok=True)
    sys.path.insert(0,str(BASE/'reference_code/dataset'))
    from experiment_ready.common import strict_starts
    from experiment_ready.additional_v1.build_sources import normalization
    old=LAST/'athens/legacy'; ds=BASE/'staging/dataset'
    lookup = {r['record_id']:r for r in load(old/'records.json')}
    assert len(lookup)==8
    for b in range(8):
        reg,=map(__import__('json').loads,(ds/'experiment_ready'/f'event2000_psgaudio_legacy_b{b:03d}'/'registry.jsonl').read_bytes().splitlines())
        rid=reg['record_id'];prev=lookup[rid];dur=reg['duration_seconds'];ref=prev['reference']
        ref_stable=len({grade(ref[k]) for k in ('manual_ahi','sleep_onset_only_ahi','including_machine_ahi')})==1
        fixed=ref_stable and all(prev[m]['status']=='SUCCESS' for m in MODES)
        ck=StageClock(old,reg,dur,ref,True)
        for m in MODES:
            out=dst/(rid+'_'+m+'.npz')
            if out.exists():continue
            if m=='Pressure':
                assert sha(ds/reg['signal_path'])==reg['signal_sha256']
                with np.load(ds/reg['signal_path'],allow_pickle=False) as sig:
                    x,valid=sig['x'],sig['signal_valid_1s']
                s,_=strict_starts(valid,x)
                with np.load(ds/reg['plan_path'],allow_pickle=False) as z:assert np.array_equal(s,z['input_starts_seconds'])
            else:
                thermal=old/'thermal'/rid
                x,valid,_=normalization(np.load(thermal/'signal_samples32.npy'),np.load(thermal/'signal_valid32.npy'))
                s,_=strict_starts(valid,x)
            run_view(out,model,ck,x,s,dur,prev[m],fixed,True)
    print('V1',len(lookup),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--limit',type=int,default=270);p.add_argument('--group',choices=['v3','legacy','both'],default='both')
    a=p.parse_args();model=FrozenNight()
    if a.group in ('v3','both'):v3(model,a.limit)
    if a.group in ('legacy','both'):v1(model)

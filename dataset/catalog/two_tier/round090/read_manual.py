"""Check pure manual PSG-IPA EDF annotations and reproduce TimeBase target labels."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
import requests

from read_native import PUB, IDS, raw, metadata
from experiment_ready.additional_v1.build_sources import decimal_tals, reference_plan, POSITIVE

SOURCE='https://physionet.org/files/psg-ipa/1.0.0/'


def manifest():
    r=requests.get(SOURCE+'SHA256SUMS.txt',timeout=(12,50))
    r.raise_for_status()
    hashes={}
    for line in r.text.splitlines():
        h,name=line.split(maxsplit=1)
        hashes[name.lstrip('*')]=h.lower()
    return hashes


def signal_header(row):
    with requests.get(SOURCE+row['source_file'],headers={'Range':'bytes=0-255'},
                      stream=True,timeout=(15,50)) as r:
        r.raise_for_status()
        if r.status_code==206:
            assert r.headers['Content-Range'].startswith('bytes 0-255/')
        b=next(r.iter_content(256))
        assert len(b)==256 and int(b[236:244])*float(b[244:252])==row['duration_seconds']
        return b[168:184]


def one(rid,scorer,header,reg,n,hashes):
    path=f'Resp_events/Annotations/manual/{rid}_manual_scorer{scorer}.edf'
    ref='manual:'+str(scorer)
    h=reg[rid,ref]['annotation_edf_sha256']
    assert hashes[path]==h
    content=raw.fetch(SOURCE+path,h)
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'manual.edf'
        f.write_bytes(content)
        annotations,clock,tk=decimal_tals(f)
    assert clock==header and list(map(float,tk))[0]==0
    assert tk==reg[rid,ref]['annotation_record_timekeeping_onsets_seconds']
    assert len(annotations)==reg[rid,ref]['all_source_TAL_rows_redecoded']
    starts=np.arange(900,n-900-80+1,10,dtype='i8')
    targets,positive,known,sleep=reference_plan(annotations,starts,n*32)
    y=targets['respiratory_target']
    # Independent binary check: at least five consecutive positive seconds
    # (160 samples) in the 320-sample target, entirely within known sleep.
    centers=positive[32*(starts[:,None]+40)+np.arange(320)]
    left=np.c_[np.zeros(len(starts),dtype='i8'),np.cumsum(centers,axis=1)]
    binary=(left[:,160:]-left[:,:-160]).max(axis=1)>=160
    good=known[starts[:,None]+40+np.arange(10)].all(axis=1)
    assert np.array_equal(y,np.where(good,binary,-1))
    events=[a for a in annotations if a['label'].lower() in POSITIVE]
    return dict(reference=ref,url=SOURCE+path,sha256=h,bytes=len(content),clock_matches=True,
                tal_count=len(annotations),respiratory_rows=len(events),
                sleep_hash=sha256(sleep.tobytes()).hexdigest(),known_hash=sha256(known.tobytes()).hexdigest(),
                labels=y.tolist())


def batch(out):
    out.mkdir(exist_ok=True,parents=True)
    hashes=manifest()
    reg={(r['record_id'],r['reference']):r for r in map(json.loads,
         (PUB/'evidence/psg_scoring_audit.jsonl').read_text('utf-8-sig').splitlines())}
    rows=metadata()
    with ThreadPoolExecutor(3) as pool:
        for rid in IDS:
            row=rows[rid]
            assert row['source_signal_sha256']==hashes[row['source_file']]
            clock=signal_header(row)
            def read(j):
                return one(rid,j,clock,reg,int(row['duration_seconds']),hashes)
            group=list(pool.map(read,range(1,13)))
            (out/(rid+'_manual.json')).write_text(json.dumps(group,separators=(',',':'))+'\n',encoding='utf8')
            print(rid,len(group),'manual tables verified',sum(r['respiratory_rows'] for r in group),flush=True)


if __name__=='__main__':
    batch(Path(sys.argv[1]))

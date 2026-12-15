"""Read a public staging demo ZIP and an optional independently obtained XML pair.

No extraction, executable payloads, personal header values or file names are
needed in the output. The second check reads only an EDF header prefix.
"""
import argparse
from collections import Counter
from decimal import Decimal as D
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

BASE=Path(__file__).resolve().parent


def header(b,expected):
    n=int(b[252:256])
    size=int(b[184:192])
    assert size==256*(n+1) and size<=len(b)
    dt=D(b[244:252].decode())
    blocks=int(b[236:244])
    ns=[int(b[256+216*n+8*j:264+216*n+8*j]) for j in range(n)]
    assert blocks>0 and size+2*blocks*sum(ns)==expected
    names=[b[256+16*j:272+16*j].decode().strip() for j in range(n)]
    assert len(set(names))==n
    return dict(blocks=blocks,duration_seconds=int(dt*blocks),samples_per_block=ns,
                rates_hz={k:float(v/dt) if dt else None for k,v in zip(names,ns)})


def demo(path):
    index=json.loads((BASE/'downloads.json').read_bytes())['arousal.bin']
    assert sha256(path.read_bytes()).hexdigest()==index['sha256']
    with ZipFile(path) as z:
        fs=sorted((f for f in z.infolist() if f.filename.lower().endswith('.edf')
                   and '/DemoFiles/' in f.filename),key=lambda f:-f.file_size)
        assert len(fs)==2 and [f.file_size for f in fs]==[60457984,16896]
        signal,score=[z.read(f) for f in fs]
    for b,expected in zip((signal,score),index['edf_blobs']):
        assert sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==expected
    assert signal[8:184]==score[8:184]
    main=header(signal,len(signal))
    labels=header(score,len(score))
    assert labels['blocks']==1 and labels['samples_per_block']==[8192]
    assert list(labels['rates_hz'])==['EDF Annotations']
    intervals=[]
    for item in score[512:].split(b'\0'):
        fields=item.split(b'\x14')
        if len(fields)<2 or not fields[1]:
            continue
        text=fields[1].split(b'@@')[0]
        if text in (b'Lights on',b'Lights off'):
            continue
        m=re.fullmatch(rb'Sleep stage (W|N1|N2|N3|R)',text)
        assert m
        start,length=map(int,fields[0].split(b'\x15'))
        assert (not intervals and start==0) or intervals[-1][1]==start
        assert start%30==length%30==0 and length>0
        intervals.append((start,start+length,m[1].decode()))
    end=main['duration_seconds']
    assert end==39360 and intervals[-1][1]==39600
    clipped=Counter()
    for a,b,stage in intervals:
        clipped[stage]+=max(0,min(end,b)-a)//30
    assert sum(clipped.values())==1312
    return dict(signal=main,matching_header_subject_and_start=True,stage_intervals=len(intervals),
                stage_end_seconds=intervals[-1][1],stage_epochs_within_signal=clipped,
                excess_seconds=intervals[-1][1]-end,excess_stage=intervals[-1][-1],
                raw_sha256=[sha256(b).hexdigest() for b in (signal,score)],respiratory_events=0,admitted=0)


def paired(prefix,xml):
    entries=json.loads((BASE/'repositories.json').read_bytes())['public_example_checks']
    with prefix.open('rb') as f:
        b=f.read(32768)
    y=xml.read_bytes()
    for p,manifest in zip((b,y),entries):
        assert len(p)==manifest['bytes_read'] and sha256(p).hexdigest()==manifest['sha256_read']
    doc=header(b,entries[0]['original_bytes'])
    assert b'<!DOCTYPE' not in y and b'<!ENTITY' not in y
    root=ET.fromstring(y)
    epoch=int(root.findtext('EpochLength'))
    n=len(root.findall('./SleepStages/SleepStage'))
    assert n*epoch==doc['duration_seconds']
    accepted={'Hypopnea','Obstructive Apnea','Central Apnea','Mixed Apnea','Obstructive Hypopnea'}
    counts=Counter()
    events=set()
    for e in root.findall('./ScoredEvents/ScoredEvent'):
        name=e.findtext('Name')
        counts[name]+=1
        if name not in accepted:
            continue
        a,d=D(e.findtext('Start')),D(e.findtext('Duration'))
        assert a>=0 and d>0 and a+d<=n*epoch
        events.add((a,d,name))
    assert len(events)==sum(counts[t] for t in accepted)==87
    return dict(header=doc,epoch_seconds=epoch,stage_epochs=n,
                event_rows=sum(counts.values()),event_types=counts,
                distinct_respiratory_intervals=len(events),
                label_settings_excluded=len(list(root.iter('ScoredEventSetting'))),
                verified_complete_signal=False,trained_or_admitted=False)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    ap=argparse.ArgumentParser()
    ap.add_argument('archive',type=Path)
    ap.add_argument('--pair',type=Path,nargs=2)
    opt=ap.parse_args()
    out={'staging_demo':demo(opt.archive)}
    if opt.pair:
        out['header_and_xml']=paired(*opt.pair)
    print(json.dumps(out,indent=2))

"""Inspect just the four EDF+ members and compare two older scoring files.

Requires Python 3.10+, NumPy, and a trusted innoextract on PATH. No software
from the example packs is run. Never emit patient identifiers or wall clocks.
"""
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import numpy as np

HERE = Path(__file__).resolve().parent
ROLES = ("Resp nasal", "SaO2", "Resp chest", "Resp abdomen")
EVENTS = {"Central apnea", "Obstructive apnea", "Mixed apnea", "Hypopnea"}


def check(b, message="Unexpected example content"):
    if not b:
        raise ValueError(message)


def labels(raw):
    check(int(raw[184:192]) == 512 and raw[256:272].strip() == b"EDF Annotations")
    check(len(raw) == 512+int(raw[236:244])*int(raw[472:480])*2)
    events, stages = [], []
    for item in raw[512:].split(b"\0"):
        if b"\x14" not in item:
            continue
        stamp,*fields=item.split(b"\x14")
        for text in fields:
            label=text.split(b"@@")[0].decode("utf8",errors="replace")
            if label not in EVENTS and not label.startswith("Sleep stage "):
                continue
            onset, length=map(Decimal,stamp.decode("ascii").split("\x15"))
            check(length>0)
            (events if label in EVENTS else stages).append((onset,length,label))
    return sorted(events), sorted(stages)


def signal(raw,events):
    check(raw[:8].strip()==b"0" and raw[192:197]==b"EDF+C")
    n=int(raw[252:256])
    h=int(raw[184:192])
    check(n==20 and h==(n+1)*256 and int(raw[236:244])==90 and int(raw[244:252])==10)
    def field(i,start,width):
        j=256+n*start+i*width
        return raw[j:j+width].decode("ascii").strip()
    names=[field(i,0,16) for i in range(n)]
    widths=[int(field(i,216,8)) for i in range(n)]
    x=np.frombuffer(raw[h:],dtype="<i2").reshape(90,sum(widths))
    parts=np.split(x,np.cumsum(widths)[:-1],axis=1)
    check(names[-1]=="EDF Annotations")
    for j,row in enumerate(parts[-1]):
        check(Decimal(row.tobytes().split(b"\x14")[0].decode("ascii"))==j*10)
    result={}
    for k in ROLES:
        i=names.index(k)
        z=parts[i].reshape(-1)
        a,b,c,d=[float(field(i,m,8)) for m in [104,112,120,128]]
        check(c<d and np.min(z)>=c and np.max(z)<=d)
        physical=a+(z.astype(np.float64)-c)*(b-a)/(d-c)
        invalid=(physical<=0)|(physical>100) if k=="SaO2" else (z==c)|(z==d)
        fs=widths[i]//10
        check(fs*10==widths[i])
        lo,hi=np.flatnonzero(np.diff(np.r_[False,invalid,False])).reshape(-1,2).T
        offsets=np.flatnonzero(invalid)
        # Each sample has a half-open timestamp in the original native frame.
        overlap=sum(any(t*fs <= int(j) < (t+length)*fs for j in offsets)
                    for t,length,_ in events)
        result[k]=dict(hz=widths[i]/10,sensor=field(i,16,80),samples=len(z),
                       invalid_native=int(invalid.sum()),digital_levels=len(np.unique(z)),
                       invalid_runs=len(lo),longest_run_samples=int((hi-lo).max(initial=0)),
                       at_digital_min=int((z==c).sum()),at_digital_max=int((z==d).sum()),
                       respiratory_events_with_invalid_native_samples=overlap,
                       sha256=sha256(z.tobytes()).hexdigest())
    return result


def read_pair(raw,score,old):
    check(raw[8:88].strip() and raw[8:88]==score[8:88] and raw[168:184]==score[168:184])
    check(score[192:197]==b"EDF+C")
    events,stages=labels(score)
    check(stages[0][0]==0 and all(a+b==c for (a,b,_),(c,_,_) in zip(stages,stages[1:])))
    end=stages[-1][0]+stages[-1][1]
    check(end==900 and all(t>=0 and t+d<=end for t,d,_ in events))
    return dict(channels=signal(raw,events),edf_sha256=sha256(raw).hexdigest(),score_sha256=sha256(score).hexdigest(),
                same_header_subject_and_start=True,continuous_scored_seconds=int(end),
                events=[dict(onset=str(t),duration=str(d),label=k) for t,d,k in events],
                distinct_intervals=len(set(events)),stage_runs=len(stages),
                matching_report_example_files=sum(score==z for z in old),
                matching_report_subject_and_start=sum(score[8:88]==z[8:88] and score[168:184]==z[168:184] for z in old),
                score_events_also_in_reports_same_times=sum(e in labels(z)[0] for e in events for z in old),
                model_windows=len(range(900,900-900-80+1,10)),admitted=False)


def run(demo, report, reader):
    meta=json.loads((HERE/"downloads.json").read_bytes())["polyman"]
    previous=json.loads((HERE.parent/"round102/downloads.json").read_bytes())["poly"]
    for path,spec in [(demo,meta),(report,previous)]:
        check(sha256(path.read_bytes()).hexdigest()==spec["sha256"],"Archive mismatch")
    with ZipFile(report) as z:
        old=[z.read(k) for k in z.namelist() if k.lower().endswith(".edf")]
        check(sorted(len(labels(t)[0]) for t in old)==[186,226])
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        packed=root/"archive.data"
        with ZipFile(demo) as z:
            check(len(z.infolist())==1)
            packed.write_bytes(z.read(z.infolist()[0]))
        dest=root/"examples"
        dest.mkdir()
        # innoextract accepts the component name on both Unix and Windows.
        cmd=[reader,"--silent","--include","PSGs","--include","Scorings"]
        subprocess.run(cmd+["--extract","--output-dir",dest,packed],check=True,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        files=sorted(p for p in dest.rglob("*") if p.is_file())
        sig=[p for p in files if p.parent.name=="PSGs" and p.suffix.lower()==".edf"]
        ann=[p for p in files if p.parent.name=="Scorings" and p.suffix.lower()==".edf"]
        check(len(files)==4 and len(sig)==len(ann)==2)
        rows=[]
        for raw in sig:
            partner,=[p for p in ann if p.stem.startswith(raw.stem+"_scoring")]
            rows.append(read_pair(raw.read_bytes(),partner.read_bytes(),old))
        rows.sort(key=lambda r:r["distinct_intervals"],reverse=True)
        check(len({r["edf_sha256"] for r in rows})==len({r["score_sha256"] for r in rows})==2)
        return rows


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("polyman",type=Path)
    ap.add_argument("report",type=Path)
    ap.add_argument("--reader",default="innoextract")
    args=ap.parse_args()
    print(json.dumps(run(args.polyman,args.report,args.reader),indent=2))

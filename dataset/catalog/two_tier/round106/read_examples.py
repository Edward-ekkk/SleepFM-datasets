"""Read a fixed set of EDF+ timeline fixtures. Run with the private input folder as argument.

Save the four files from downloads.json using their dictionary keys. Optional
republication checks require the four additional Git blobs in mirrors.json
(decoded bytes, also named by key) and the round102 PolymanReport as report.zip.
"""
from datetime import datetime
from decimal import Decimal
from hashlib import sha1,sha256
from pathlib import Path
from zipfile import ZipFile
import argparse
import json

HERE=Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


def verified(folder,index):
    output={}
    for name,meta in index.items():
        b=(folder/name).read_bytes()
        assert len(b)==meta["source_bytes"]==meta["read_bytes"]
        assert sha256(b).hexdigest()==meta["sha256"]
        assert sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==meta["git_blob"]
        output[name]=b
    return output


def read_ox(b):
    assert int(b[184:192])==1280 and int(b[252:256])==4
    assert Decimal(b[244:252].decode())==4
    assert [b[256+i*16:272+i*16].strip() for i in range(4)]==[b"SaO2",b"HR",b"Move",b"EDF Annotations"]
    assert [int(b[1120+i*8:1128+i*8]) for i in range(4)]==[1,1,1,128]
    count=int(b[236:244])
    assert len(b)==1280+262*count
    start=datetime.strptime(b[168:184].decode(),"%d.%m.%y%H.%M.%S")
    t=[];values=bytearray()
    for pos in range(1280,len(b),262):
        values.extend(b[pos:pos+6])
        onset=b[pos+6:pos+262].split(b"\x14",1)[0]
        t.append(int(onset))
    assert t[0]==0 and all(y-x>=4 for x,y in zip(t,t[1:]))
    return start,t,values,b[640:800]


def assess(folder,mirrors=False):
    files=verified(folder,load(HERE/"downloads.json"))
    whole=files["01.edf"]
    assert whole[192:197]==b"EDF+D"
    start,t,values,scale=read_ox(whole)
    combined=[];offsets=[];n=[];stream=bytearray()
    for key in ("05.edf","06.edf","07.edf"):
        b=files[key]
        assert b[192:197]==b"EDF+C"
        first,tm,samples,sc=read_ox(b)
        assert sc==scale and tm==list(range(0,4*len(tm),4))
        offset=int((first-start).total_seconds())
        offsets.append(offset)
        combined.extend(offset+k for k in tm)
        stream.extend(samples)
        n.append(len(tm))
    assert t==combined and stream==values
    gaps=[[x+4,y] for x,y in zip(t,t[1:]) if y>x+4]
    result=dict(channels=["SaO2","HR","Move"],seconds_per_block=4,
                blocks=len(t),part_blocks=n,offsets_seconds=offsets,
                recorded_seconds=len(t)*4,elapsed_seconds=t[-1]+4,
                intervals_without_blocks=gaps,gap_seconds=sum(y-x for x,y in gaps),
                matching_numeric_samples=len(values)//2,matching_scale=True,
                digital_sha256=sha256(values).hexdigest(),admitted=0)
    assert result["gap_seconds"]+result["recorded_seconds"]==result["elapsed_seconds"]
    if not mirrors:
        return result
    other=verified(folder,load(HERE/"mirrors.json"))
    demo=load(HERE.parent/"round104/checked.json")[0]
    same=[k for k,b in other.items() if sha256(b).hexdigest()==demo["edf_sha256"]]
    assert sorted(same)==["02.edf","19.edf"]
    b=other["17.edf"]
    assert int(b[184:192])==768 and int(b[236:244])==1 and int(b[244:252])==900
    assert b[256:272].strip()==b"SaO2" and int(b[688:696])==3600
    assert sha256(b[768:7968]).hexdigest()==demo["channels"]["SaO2"]["sha256"]
    events=[]
    for item in b[7968:].split(b"\x00"):
        fields=item.split(b"\x14")
        if len(fields)<2 or fields[1].split(b"@@")[0]!=b"Obstructive apnea":
            continue
        events.append(tuple(Decimal(v.decode()) for v in fields[0].split(b"\x15")))
    expected=[(Decimal(e["onset"]),Decimal(e["duration"])) for e in demo["events"] if e["label"]=="Obstructive apnea"]
    assert events==expected and len(events)==8
    package=folder/"report.zip"
    assert sha256(package.read_bytes()).hexdigest()==load(HERE.parent/"round102/downloads.json")["poly"]["sha256"]
    with ZipFile(package) as archive:
        matches=[i for i,name in enumerate((k for k in archive.namelist() if k.lower().endswith(".edf")),1)
                 if archive.read(name)==other["14.edf"]]
    assert matches==[2]
    result["known_examples"]=dict(identical_to_round104_first_signal=sorted(same),
                                  oxygen_and_event_excerpt="17.edf",matching_SaO2_samples=3600,
                                  matching_obstructive_intervals=len(events),
                                  identical_to_round102_second_score="14.edf")
    return result


if __name__=="__main__":
    if not __debug__:
        raise ValueError("Enable assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--mirrors",action="store_true")
    args=parser.parse_args()
    print(json.dumps(assess(args.folder,args.mirrors),indent=2))

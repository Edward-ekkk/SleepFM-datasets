"""Read only signal members of two pinned EDF examples. No executable is run."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
import argparse
import numpy as np
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def inspect(raw):
    assert raw[:8].strip() == b'0'
    n, h = int(raw[252:256]), int(raw[184:192])
    blocks, seconds = int(raw[236:244]), int(raw[244:252])
    assert h == 256*(n+1)
    data = np.frombuffer(raw[h:],dtype='<i2').reshape(blocks,-1)
    def fields(offset,width):
        start = 256+n*offset
        return [raw[start+i*width:start+(i+1)*width].decode('latin1').strip() for i in range(n)]
    labels = fields(0,16)
    sensors = fields(16,80)
    counts = list(map(int,fields(216,8)))
    assert sum(counts)==data.shape[1]
    vals = np.split(data, np.cumsum(counts)[:-1],axis=1)
    report = dict(blocks=blocks,block_seconds=seconds,duration_seconds=blocks*seconds,labels=labels,
                  possible_windows=len(range(900,blocks*seconds-900-80+1,10)),sensors={})
    for i,k in enumerate(labels):
        sig = vals[i]
        if k.startswith("Resp ") or k=="SaO2":
            report["sensors"][k]=dict(transducer=sensors[i],hz=counts[i]/seconds,
                                      digital_unique=len(np.unique(sig)),
                                      digital_sha256=sha256(sig.tobytes()).hexdigest())
        if k=="Hypnogram":
            report["hypnogram_counts"]=dict(Counter(map(str,sig.ravel())))
        if k=="EDF Annotations":
            notes=Counter()
            for j,row in enumerate(sig):
                tals=[a for a in row.tobytes().split(b'\x00') if a]
                assert float(tals[0].split(b'\x14')[0])==j*seconds
                for tal in tals:
                    notes.update(a.strip().decode("utf8") for a in tal.split(b'\x14')[1:] if a.strip())
            assert notes=={"QRS":1556},notes
            report["annotations"]=dict(notes)
    return report,data


def run(folder):
    specs=json.loads((HERE/"downloads.json").read_text(encoding="utf8"))
    results={}
    for key,spec in specs.items():
        src=folder/key
        if not src.exists():
            src=folder/spec["filename"]
        assert sha256(src.read_bytes()).hexdigest()==spec["sha256"]
        with ZipFile(src) as archive:
            parts=sorted([inspect(archive.read(t)) for t in archive.infolist()
                          if Path(t.filename).suffix.lower() in {".edf",".rec"}],key=lambda x:x[1].shape[1])
        assert all(info['possible_windows']==0 for info,_ in parts)
        results[key]=dict(members=[info for info,_ in parts])
        if key=="osas":
            (a,x),(b,y)=parts
            assert a['labels']==b['labels'][:-1] and a['sensors']==b['sensors']
            assert x.shape==(120,16001) and y.shape==(120,16201) and np.array_equal(x,y[:,:x.shape[1]])
            results[key].update(identical_common_channels=len(a['labels']),
                                common_payload_sha256=sha256(x.tobytes()).hexdigest())
        else:
            assert len(parts)==1 and list(parts[0][0]['sensors'])==['Resp oro-nasal']
    return results


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("folder",type=Path)
    print(json.dumps(run(ap.parse_args().folder),indent=2))

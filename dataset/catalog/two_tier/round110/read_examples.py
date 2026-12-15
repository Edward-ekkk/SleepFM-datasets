"""Inspect one of the two Zenodo ZIPs without extracting files to disk.

python read_examples.py 25017674 [local.zip]
python read_examples.py 25213522 [local.zip]
Only reads the channel table, never exports patient or recording headers.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

def layout(data):
    n=int(data[252:256])
    seconds=float(data[244:252])
    count=int(data[236:244])
    h=int(data[184:192])
    if seconds<=0 or n<1 or h!=256+256*n or h>len(data):
        raise ValueError("Unexpected header")
    labels=[data[256+16*i:272+16*i].decode("latin1").strip() for i in range(n)]
    samples=[int(data[256+216*n+8*i:264+216*n+8*i]) for i in range(n)]
    if h+2*count*sum(samples)!=len(data):
        raise ValueError("Recording length disagrees with EDF header")
    return dict(sha256=sha256(data).hexdigest(),bytes=len(data),seconds=count*seconds,
                channels=[[name,num/seconds] for name,num in zip(labels,samples)])

def main():
    m=json.loads(Path(__file__).with_name("bundles.json").read_bytes())
    parser=argparse.ArgumentParser()
    parser.add_argument("release",choices=sorted(m["edf_examples"]))
    parser.add_argument("zipfile",nargs="?",type=Path)
    args=parser.parse_args()
    proof,=[v for v in m["downloads"] if v["release_id"]==args.release]
    if args.zipfile:
        payload=args.zipfile.read_bytes()
    else:
        with urlopen(proof["url"],timeout=120) as response:
            payload=response.read(proof["bytes"]+1)
    if sha256(payload).hexdigest()!=proof["sha256"]:
        raise ValueError("ZIP changed")
    with ZipFile(BytesIO(payload)) as z:
        rows=[dict(file=item.filename,**layout(z.read(item))) for item in z.infolist()
              if item.filename.lower().endswith(".edf")]
    if rows!=m["edf_examples"][args.release]:
        raise ValueError("EDF inventory changed")
    print(json.dumps(rows,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()

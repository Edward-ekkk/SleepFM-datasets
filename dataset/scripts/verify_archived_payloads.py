"""Read the public, version-pinned GitHub LFS bodies and verify their byte identities."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError


COMMIT = "2402d6df7a27c872b1adf96ea3c53e8e1bd26033"
BASE = "https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/" + COMMIT + "/"


def verify(item):
    path, size, expected = item
    url = BASE + quote(path, safe="/")
    for attempt in range(3):
        try:
            digest = hashlib.sha256()
            length = 0
            with urlopen(Request(url, headers={"User-Agent": "SleepFM-datasets-restore-check"}), timeout=70) as response:
                while chunk := response.read(1024*1024):
                    length += len(chunk)
                    if length > size:
                        raise ValueError("Object exceeds expected length")
                    digest.update(chunk)
            if length != size or digest.hexdigest() != expected:
                raise ValueError("Size or hash mismatch")
            return {"sha256":expected,"bytes":size,"url":url,"path":path,"commit":COMMIT,"anonymous_full_body_verified":True}
        except (ValueError, OSError) as exc:
            error = str(exc)
            if isinstance(exc, HTTPError) and exc.code in (401,403,404,509):
                break
            time.sleep(2**attempt)
    return {"sha256":expected,"bytes":size,"url":url,"error":error,"anonymous_full_body_verified":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part",type=int)
    parser.add_argument("parts",type=int)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    by_hash={}
    for file in sorted(Path("dataset/partially_compatible").glob("*/PAYLOADS.json")):
        for f in json.loads(file.read_text("utf8"))["files"]:
            by_hash.setdefault(f["sha256"],(f["path"],f["bytes"],f["sha256"]))
    if len(by_hash)!=6670 or not 0<=args.part<args.parts:
        raise ValueError("Unexpected archive scope")
    rows=sorted(by_hash.values(),key=lambda r:r[2])[args.part::args.parts]
    with args.out.open("w",encoding="utf8") as out, ThreadPoolExecutor(max_workers=3) as pool:
        for i, row in enumerate(pool.map(verify,rows),1):
            out.write(json.dumps(row)+"\n")
            if i%100==0: print(f"Read {i}/{len(rows)}",flush=True)


if __name__=="__main__":
    main()

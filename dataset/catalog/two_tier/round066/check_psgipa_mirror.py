"""Verify entire renamed EDFs with the mirror's hash and the original publisher's hash."""

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests


MIRROR = "https://data.nemar.org/nm001152/v1.0.2/"
SOURCE = "https://physionet.org/files/psg-ipa/1.0.0/"
PIN = "9bafb0a8504798aa2523d093a54d0f45b2be99ad"
REG = ("https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/" + PIN
       + "/dataset/experiment_ready/additional_v1/inference_registry.jsonl")


def fetch(url, headers=None):
    r = requests.get(url, headers=headers, timeout=(15, 60))
    r.raise_for_status()
    return r


def verify(job):
    item, row, source_hash = job
    rid = row["record_id"]
    size = item["size"]
    native = SOURCE + row["source_file"]
    if not (size == row["source_bytes"] and source_hash == row["source_signal_sha256"]
            and item["checksum_algorithm"] == "sha256"):
        raise ValueError(f"Registry and publisher disagree for {rid}")
    # The first 256 bytes contain the EDF file header fields anonymised by NEMAR.
    original = fetch(native, {"Range": "bytes=0-255", "Accept-Encoding": "identity"})
    if original.headers.get("Content-Range") != f"bytes 0-255/{size}" or len(original.content) != 256:
        raise ValueError(f"Unexpected original header range for {rid}")
    for attempt in range(3):
        whole, restored, tail = (hashlib.sha256() for _ in range(3))
        try:
            with requests.get(item["bytes_url"], stream=True, headers={"Accept-Encoding": "identity"},
                              timeout=(20, 100)) as r:
                r.raise_for_status()
                if r.status_code != 200:
                    raise ValueError(f"Expected entire mirror file for {rid}, got {r.status_code}")
                mirror_header = r.raw.read(256)
                if len(mirror_header) != 256:
                    raise OSError("Incomplete EDF header")
                whole.update(mirror_header)
                restored.update(original.content)
                length = 256
                for block in r.raw.stream(2**20, decode_content=False):
                    length += len(block)
                    whole.update(block)
                    restored.update(block)
                    tail.update(block)
            if length != size:
                raise OSError("Incomplete mirror file")
            break
        except (OSError, requests.RequestException):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if whole.hexdigest() != item["checksum"] or restored.hexdigest() != source_hash:
        raise ValueError(f"Byte identity not established for {rid}")
    offsets = [i for i,(a,b) in enumerate(zip(original.content, mirror_header)) if a!=b]
    changed = [name for lo,hi,name in [(0,8,"version"),(8,88,"patient_field"),
               (88,168,"recording_field"),(168,176,"date"),(176,184,"time"),
               (184,256,"geometry_or_reserved")] if any(lo<=i<hi for i in offsets)]
    return dict(record_id=rid, native_path=row["source_file"], mirror_path=item["path"],
                bytes=size, native_sha256=source_hash, mirror_sha256=whole.hexdigest(),
                sha256_from_offset_256=tail.hexdigest(), changed_fields=changed,
                different_header_bytes=len(offsets), restored_full_hash_matches=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    manifest=fetch(MIRROR+"manifest.json").json()
    official={p.strip():h for h,p in (line.split(maxsplit=1) for line in fetch(SOURCE+"SHA256SUMS.txt").text.splitlines() if line.strip())}
    rows=[r for r in map(json.loads,fetch(REG).content.splitlines()) if r["dataset_id"]=="PSG_IPA"]
    edfs={i["path"].split("/")[0]:i for i in manifest if i["path"].endswith(".edf")}
    tasks={"EEG_arousals":"EEGarousals","Limb_movements":"Limbmovements",
           "Resp_events":"Respevents","Sleep_stages":"Sleepstages"}
    jobs=[]
    for r in rows:
        key="sub-"+tasks[r["source_file"].split("/")[0]]+r["record_id"].split("_")[0]
        jobs.append((edfs[key],r,official[r["source_file"]]))
    assert len(rows)==len(edfs)==len({v[0]["path"] for v in jobs})==20
    with ThreadPoolExecutor(4) as pool:
        results=list(pool.map(verify,jobs))
    assert len({r["sha256_from_offset_256"] for r in results})==len(results)
    args.output.write_text(json.dumps(dict(upstream=SOURCE,mirror=MIRROR,records=results,
        complete_edfs=len(results),bytes_verified=sum(r["bytes"] for r in results),
        additional_original_recordings=0),indent=2)+"\n",encoding="utf-8")
    print(len(results),sum(r["bytes"] for r in results),flush=True)


if __name__=="__main__":
    main()

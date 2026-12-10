"""Publish the pinned direct sources, then independently stream and hash every public original."""
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from zipfile import ZipFile

MANIFEST = Path("dataset/catalog/cloud_archive/20261210/batch02.json")
batch = json.loads(MANIFEST.read_text("utf8"))
repo, tag = batch["repository"], batch["tag"]
assets, files = batch["assets"], batch["files"]
download = f"https://github.com/{repo}/releases/download/{tag}/"
BLOCK = 2**20

def gh(*args):
    return subprocess.check_output(["gh",*args],text=True)

def info():
    return json.loads(gh("release","view",tag,"--repo",repo,"--json","isDraft,assets"))

def validate_asset(name, remote, expected):
    if remote["state"].lower()!="uploaded" or remote["size"]!=expected["bytes"] or remote["digest"]!="sha256:"+expected["sha256"]:
        raise ValueError("Asset on GitHub differs: "+name)

def retry(fn, *args):
    for i in range(4):
        try:
            return fn(*args)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            print("Transfer attempt",i+1,"failed:",str(error)[:260],flush=True)
            if i==3: raise
            time.sleep(2**i)

def http(url):
    response=urlopen(Request(url,headers={"User-Agent":"SleepFM public archive verifier","Accept-Encoding":"identity"}),timeout=120)
    if response.status!=200:
        response.close()
        raise ValueError("Expected complete HTTP 200")
    return response

def stream_part(src, expected, whole=None, dest=None):
    digest=hashlib.sha256()
    left=expected["bytes"]
    while left:
        chunk=src.read(min(left,BLOCK))
        if not chunk: raise ValueError("Truncated download")
        left-=len(chunk)
        digest.update(chunk)
        if whole is not None: whole.update(chunk)
        if dest is not None: dest.write(chunk)
    if digest.hexdigest()!=expected["sha256"]: raise ValueError("File or part SHA-256 mismatch")

def require_end(src):
    if src.read(1): raise ValueError("Unexpected trailing data")

def upload_original(f):
    known={a["name"]:a for a in info()["assets"]}
    for a in f["parts"]:
        if a in known: validate_asset(a,known[a],assets[a])
    if all(a in known for a in f["parts"]): return
    if not info()["isDraft"]: raise ValueError("Missing asset on a published batch")
    url=f["source_url"]
    if urlsplit(url).scheme!="https" or urlsplit(url).hostname not in {"ndownloader.figshare.com","data.mendeley.com","zenodo.org"}:
        raise ValueError("Unexpected origin")
    print("Fetching source:",f["paths"][0],flush=True)
    whole=hashlib.sha256()
    with tempfile.TemporaryDirectory() as directory,http(url) as source:
        for a in f["parts"]:
            path=Path(directory)/a
            with path.open("wb") as output:
                stream_part(source,assets[a],whole,output)
            if a not in known:
                gh("release","upload",tag,str(path),"--repo",repo)
            path.unlink()
        require_end(source)
    if whole.hexdigest()!=f["sha256"]: raise ValueError("Complete source SHA-256 mismatch")
    print("Source complete:",f["paths"][0],flush=True)

def read_original(f):
    whole=hashlib.sha256()
    for a in f["parts"]:
        with http(download+quote(a,safe="")) as response:
            stream_part(response,assets[a],whole)
            require_end(response)
    if whole.hexdigest()!=f["sha256"] or sum(assets[a]["bytes"] for a in f["parts"])!=f["bytes"]:
        raise ValueError("Public reconstructed original differs")
    print("Anonymous readback complete:",f["paths"][0],flush=True)

def read_bundle(name, members):
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/name
        with http(download+quote(name,safe="")) as response,path.open("wb") as out:
            stream_part(response,assets[name],dest=out)
            require_end(response)
        with ZipFile(path) as z:
            if sorted(z.namelist())!=sorted(f["member"] for f in members): raise ValueError("Unexpected bundle members")
            for f in members:
                with z.open(f["member"]) as body:
                    stream_part(body,f)
                    require_end(body)
    print("Anonymous bundle and all originals matched:",name,len(members),flush=True)

def main():
    if (repo,tag)!=("Edward-ekkk/SleepFM-datasets","originals-20261210-02") or os.environ.get("GITHUB_REPOSITORY")!=repo:
        raise ValueError("Wrong repository")
    if len(files)!=671 or len({f["sha256"] for f in files})!=671 or sum(f["bytes"] for f in files)!=6386135354:
        raise ValueError("Unexpected original-file inventory")
    for name in assets:
        if Path(name).name!=name or name.startswith("-") or assets[name]["bytes"]>=2**31: raise ValueError("Invalid asset")
    direct=[f for f in files if "parts" in f]
    bundles=defaultdict(list)
    for f in files:
        if "asset" in f: bundles[f["asset"]].append(f)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda f:retry(upload_original,f),sorted(direct,key=lambda f:-f["bytes"])))
    release=info(); remote={a["name"]:a for a in release["assets"]}
    if set(remote)-{"PUBLIC_READBACK.json"}!=set(assets): raise ValueError("Release asset set incomplete or contains unexpected data")
    for a,e in assets.items(): validate_asset(a,remote[a],e)
    if release["isDraft"]: gh("release","edit",tag,"--repo",repo,"--draft=false","--latest=false")
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(retry,read_original,f) for f in direct]
        jobs.extend(pool.submit(retry,read_bundle,a,members) for a,members in bundles.items())
        for job in jobs: job.result()
    receipt={"repository":repo,"tag":tag,"verification":"anonymous_full_body_sha256",
             "manifest_sha256":hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
             "total_bytes":sum(f["bytes"] for f in files),
             "assets":[{"name":n,"url":download+quote(n,safe=""),**v} for n,v in assets.items()],
             "files":[{k:v for k,v in f.items() if k!="source_url"} for f in files]}
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/"PUBLIC_READBACK.json"
        data=(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n").encode()
        path.write_bytes(data)
        if path.name not in remote: gh("release","upload",tag,str(path),"--repo",repo)
        with http(download+path.name) as response:
            if response.read(len(data)+1)!=data: raise ValueError("Public receipt differs")
    print("Verified 671 distinct originals and 672 original paths.",flush=True)

if __name__=="__main__": main()

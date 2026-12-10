"""Mirror individually approved original files to public URLs and verify their complete bodies."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import time
from urllib.parse import quote, urlsplit

from publish_direct_originals import REPOSITORY, data_commit, gh, require, verify_output

MANIFEST = Path("dataset/catalog/cloud_archive/20261210/final_originals.json")
TAG = "verified-original-files-20261210-03"
BRANCH = "archive-original-files-20261210-03"
ORIGINS = {"physionet.org", "physionet-open.s3.amazonaws.com", "zenodo.org", "ndownloader.figshare.com",
           "figshare.com", "data.mendeley.com"}

def public_url(file):
    if file["storage"] == "git":
        return f"https://raw.githubusercontent.com/{REPOSITORY}/{TAG}/"+quote(file["source"]+"/"+file["path"],safe="/")
    return f"https://github.com/{REPOSITORY}/releases/download/{TAG}/"+quote(PurePosixPath(file["path"]).name,safe="")

def fetch(file, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("wb+") as dest:
        verify_output(file["origin_url"],file,dest)

def authenticated_assets():
    return json.loads(gh("release","view",TAG,"--repo",REPOSITORY,"--json","assets,isDraft,body,tagName"))

def assert_asset(asset, file):
    require(asset["state"].lower()=="uploaded" and asset["size"]==file["bytes"] and asset["digest"]=="sha256:"+file["sha256"],
            "Remote asset conflicts with the original: "+asset["name"])

def main():
    raw=MANIFEST.read_bytes()
    batch=json.loads(raw)
    require(batch["repository"]==REPOSITORY==os.environ.get("GITHUB_REPOSITORY") and batch["tag"]==TAG, "Wrong repository or tag")
    files=batch["files"]
    require(len({(f["source"],f["path"]) for f in files})==len(files),"Duplicate source path")
    for f in files:
        path=PurePosixPath(f["path"])
        require(re.fullmatch(r"[A-Za-z0-9_-]+",f["source"]) and f["source"] in batch["sources"],"Invalid source")
        require(str(path)==f["path"] and not path.is_absolute() and not any(s.startswith(".") or "\\" in s for s in path.parts),"Unsafe path")
        url=urlsplit(f["origin_url"])
        require(url.scheme=="https" and url.hostname in ORIGINS and f["bytes"]<2**31 and re.fullmatch(r"[0-9a-f]{64}",f["sha256"]),"Invalid origin/size/hash")
        require(f["storage"] in ("git","release") and f["url"]==public_url(f),"Unexpected download mapping")
    small=[f for f in files if f["storage"]=="git"]
    big=[f for f in files if f["storage"]=="release"]
    names={PurePosixPath(f["path"]).name for f in big}
    require(len(names)==len(big) and "DIRECT_READBACK.json" not in names,"Duplicate asset basename")
    with tempfile.TemporaryDirectory() as scratch:
        tmp=Path(scratch); tree=tmp/"tree";tree.mkdir()
        intro=[f"# Original dataset downloads ({TAG})","",
               "Unmodified source files. The catalog contains the source URL and SHA-256 for each original file.",
               f"[File catalog](https://github.com/{REPOSITORY}/blob/main/{MANIFEST.as_posix()})", ""]
        for source in batch["sources"].values():
            intro.extend([f"### {source['title']}","",source["attribution"],"",
                          f"[Original publication]({source['source_url']}) · [{source['license']}]({source['license_url']})",""])
        notes=tmp/"notes.md";notes.write_text("\n".join(intro),encoding="utf8")
        (tree/"README.md").write_bytes(notes.read_bytes())
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda f:fetch(f,tree/f["source"]/f["path"]),small))
        commit=data_commit({"direct_release":TAG,"data_branch":BRANCH},tree,notes)
        listing=json.loads(gh("release","list","--repo",REPOSITORY,"--limit","100","--json","tagName"))
        if TAG not in {r["tagName"] for r in listing}:
            gh("release","create",TAG,"--repo",REPOSITORY,"--verify-tag","--draft","--title","Verified source originals, batch 3","--notes-file",str(notes))
        info=authenticated_assets()
        require(info["body"].strip()==notes.read_text("utf8").strip() and info["tagName"]==TAG,"Unexpected release metadata")
        stored={a["name"]:a for a in info["assets"]}
        require(set(stored)<=names|{"DIRECT_READBACK.json"},"Unexpected assets")
        def upload(f):
            name=PurePosixPath(f["path"]).name
            if name in stored:
                assert_asset(stored[name],f);return
            require(info["isDraft"],"Incomplete published release")
            with tempfile.TemporaryDirectory(dir=tmp) as d:
                body=Path(d)/name
                fetch(f,body)
                for attempt in range(5):
                    try:
                        gh("release","upload",TAG,str(body),"--repo",REPOSITORY)
                        break
                    except subprocess.CalledProcessError:
                        found=next((a for a in authenticated_assets()["assets"] if a["name"]==name),None)
                        if found:
                            assert_asset(found,f);break
                        if attempt==4:raise
                        time.sleep(10 * (attempt+1))
            print("Uploaded original:",name,f["bytes"],flush=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(upload,sorted(big,key=lambda x:-x["bytes"])))
        info=authenticated_assets(); stored={a["name"]:a for a in info["assets"]}
        require(set(stored)-{"DIRECT_READBACK.json"}==names,"Incomplete upload")
        for f in big: assert_asset(stored[PurePosixPath(f["path"]).name],f)
        if info["isDraft"]: gh("release","edit",TAG,"--repo",REPOSITORY,"--draft=false","--latest=false")
        with ThreadPoolExecutor(max_workers=5) as pool:
            for i,_ in enumerate(pool.map(lambda f:verify_output(f["url"],f),sorted(files,key=lambda f:-f["bytes"])),1):
                if i%50==0:print("Public originals verified:",i,flush=True)
        obj={"repository":REPOSITORY,"tag":TAG,"data_commit":commit,"manifest_sha256":sha256(raw).hexdigest(),
             "verification":"anonymous_full_body_sha256","files":files}
        receipt=tmp/"DIRECT_READBACK.json"
        receipt.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode())
        if receipt.name not in stored: gh("release","upload",TAG,str(receipt),"--repo",REPOSITORY)
        verify_output(f"https://github.com/{REPOSITORY}/releases/download/{TAG}/DIRECT_READBACK.json",
                      {"bytes":receipt.stat().st_size,"sha256":sha256(receipt.read_bytes()).hexdigest()})
        print("All originals publicly re-downloaded and SHA-256 verified",len(files),flush=True)

if __name__=="__main__":main()

"""Publish a licensed, SHA-256-pinned batch and verify every public Release asset."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def check_transfer(url, item, destination=None):
    for attempt in range(3):
        digest = hashlib.sha256()
        length = 0
        try:
            request = Request(url, headers={"User-Agent": "SleepFM-datasets archive verification"})
            with urlopen(request, timeout=100) as response:
                f = destination.open("wb") if destination else None
                try:
                    while block := response.read(2**20):
                        length += len(block)
                        if length > item["bytes"]:
                            raise ValueError("Response longer than manifest")
                        digest.update(block)
                        if f:
                            f.write(block)
                finally:
                    if f:
                        f.close()
            if (length, digest.hexdigest()) != (item["bytes"], item["sha256"]):
                raise ValueError("Byte count or SHA-256 mismatch")
            return
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text("utf8"))
    repo, tag = manifest["repository"], manifest["tag"]
    if os.environ.get("GITHUB_REPOSITORY", repo) != repo:
        raise ValueError("Wrong repository")
    allowed_hosts = {"physionet.org", "www.physionet.org", "zenodo.org", "www.fdr.uni-hamburg.de"}
    items = []
    notes = ["Original files, unchanged. Each dataset retains its source license and attribution.", ""]
    for source in manifest["sources"].values():
        notes += [f"- [{source['title']}]({source['source']}). {source['attribution']}. "
                  f"[{source['license']}]({source['license_url']}). {source.get('platform_citation', '')}"]
        items.extend(source["files"])
    names = {item["name"] for item in items}
    if len(names) != len(items) or "PUBLIC_READBACK.json" in names:
        raise ValueError("Duplicate or reserved asset names")
    for item in items:
        url = urlsplit(item["source_url"])
        if (url.scheme != "https" or url.hostname not in allowed_hosts or
                Path(item["name"]).name != item["name"] or item["name"].startswith("-")):
            raise ValueError("Unexpected source URL or asset name")
    # Authenticated listing includes our draft on retries. An unrelated matching asset
    # is never overwritten. Original requests and public verification carry no token.
    def release_info():
        return json.loads(gh("release", "view", tag, "--repo", repo, "--json", "assets,isDraft"))

    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        note = work / "notes.md"
        note.write_text("\n".join(notes) + "\n", encoding="utf8")
        releases = json.loads(gh("release", "list", "--repo", repo, "--limit", "100", "--json", "tagName"))
        if tag not in {r["tagName"] for r in releases}:
            gh("release", "create", tag, "--repo", repo, "--draft", "--target", os.environ.get("GITHUB_SHA", "main"),
               "--title", "Verified originals · CAP, EITprocessing, RespDB and mask airflow",
               "--notes-file", str(note))
        info = release_info()
        stored = {a["name"]: a for a in info["assets"]}
        for item in items:
            name = item["name"]
            print("Checking asset:", name, flush=True)
            if name in stored:
                asset = stored[name]
                if asset["size"] != item["bytes"] or asset.get("digest") != "sha256:" + item["sha256"]:
                    raise ValueError(f"Conflicting existing asset: {name}")
                continue
            if not info["isDraft"]:
                raise ValueError("Refusing to change a published source batch")
            path = work / name
            check_transfer(item["source_url"], item, path)
            gh("release", "upload", tag, str(path), "--repo", repo)
            path.unlink()
        info = release_info()
        stored = {a["name"]: a for a in info["assets"]}
        for item in items:
            asset = stored[item["name"]]
            if asset["size"] != item["bytes"] or asset["digest"] != "sha256:" + item["sha256"]:
                raise ValueError("GitHub asset digest mismatch")
        if info["isDraft"]:
            gh("release", "edit", tag, "--repo", repo, "--draft=false", "--latest=false")
        receipt = []
        for item in items:
            url = f"https://github.com/{repo}/releases/download/{tag}/{quote(item['name'])}"
            check_transfer(url, item)
            receipt.append({"name": item["name"], "bytes": item["bytes"], "sha256": item["sha256"], "url": url})
            print("Public full-body hash matched:", item["name"], flush=True)
        content = {"repository": repo, "tag": tag, "verification": "anonymous_full_body_sha256",
                   "files": receipt, "total_bytes": sum(f["bytes"] for f in receipt)}
        path = work / "PUBLIC_READBACK.json"
        path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf8")
        if path.name not in stored:
            gh("release", "upload", tag, str(path), "--repo", repo)
        check_transfer(f"https://github.com/{repo}/releases/download/{tag}/{path.name}",
                       {"bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()

"""Publish individually downloadable bytes from five release bundles and verify every public URL."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZipFile


CONFIG = Path("dataset/catalog/cloud_archive/20261210/direct02.json")
REPOSITORY = "Edward-ekkk/SleepFM-datasets"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(args, **kwargs):
    return subprocess.check_output(args, text=True, **kwargs).strip()


def verify_output(url, expected, dest=None):
    for attempt in range(6):
        try:
            req = Request(url, headers={"User-Agent": "SleepFM anonymous source verifier", "Accept-Encoding": "identity"})
            digest = hashlib.sha256()
            length = 0
            with urlopen(req, timeout=90) as response:
                require(response.status == 200, f"Incomplete response for {url}")
                if dest:
                    dest.seek(0)
                    dest.truncate(0)
                while data := response.read(1024 * 1024):
                    length += len(data)
                    require(length <= expected["bytes"], f"Unexpected response length for {url}")
                    digest.update(data)
                    if dest:
                        dest.write(data)
            require(length == expected["bytes"] and digest.hexdigest() == expected["sha256"], f"SHA-256 mismatch for {url}")
            return
        except (OSError, ValueError) as exc:
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)


def release_info(tag):
    url = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/{tag}"
    req = Request(url, headers={"User-Agent": "SleepFM public release audit"})
    try:
        with urlopen(req, timeout=45) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def gh(*args):
    return run(["gh", *args])


def extract_bundles(config, batch, tmp, worktree):
    groups = defaultdict(list)
    for row in batch["files"]:
        if row["source"] in config["sources"]:
            require("asset" in row and row["asset"] == row["source"] + "--originals.zip", "Unexpected source asset")
            groups[row["asset"]].append(row)
    require(len(groups) == 5, "Expected five source packages")
    result = []
    paths = set()
    for asset, rows in sorted(groups.items()):
        archive = tmp / asset
        src = f"https://github.com/{REPOSITORY}/releases/download/{config['source_release']}/{quote(asset)}"
        with archive.open("wb+") as output:
            verify_output(src, batch["assets"][asset], output)
        with ZipFile(archive) as bundle:
            require(sorted(bundle.namelist()) == sorted(row["member"] for row in rows), f"Unexpected members in {asset}")
            for row in rows:
                data = bundle.read(row["member"])
                require(len(data) == row["bytes"] and hashlib.sha256(data).hexdigest() == row["sha256"], "Member mismatch")
                for path in row["paths"]:
                    rel = PurePosixPath(path)
                    require(str(rel) == path and not rel.is_absolute() and all(p.casefold() not in {".git", "..", "."} for p in rel.parts), "Unsafe source filename")
                    full = PurePosixPath(row["source"], rel)
                    require(full not in paths, "Duplicate source filename")
                    paths.add(full)
                    attachment = rel.suffix.lower() == ".mat"
                    if attachment:
                        require(row["source"] == "CLINICAL_RADAR_12186516" and len(rel.parts) == 1, "Unexpected MAT asset")
                    dest = tmp / rel.name if attachment else worktree / full
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with dest.open("xb") as out:
                        out.write(data)
                    result.append({"source": row["source"], "path": path, "bytes": len(data), "sha256": row["sha256"], "attachment": attachment})
        print("Verified complete source package and all original members:", asset, flush=True)
    require(sum(not f["attachment"] for f in result) == config["git_paths"] and sum(f["attachment"] for f in result) == config["mat_assets"], "Unexpected publication counts")
    return sorted(result, key=lambda f:(f["source"], f["path"]))


def data_commit(config, folder, notes):
    branch, tag = config["data_branch"], config["direct_release"]
    remote = f"https://github.com/{REPOSITORY}.git"
    def git(*args):
        return run(["git", "-C", str(folder), "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential", *args])
    git("init", "--quiet", "-b", branch)
    git("config", "core.autocrlf", "false")
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    git("add", "--all")
    tree = git("write-tree")
    ref = "refs/heads/" + branch
    if git("ls-remote", remote, ref):
        git("fetch", "--no-tags", "--depth=1", remote, ref)
        require(git("rev-parse", "FETCH_HEAD^{tree}") == tree, "Existing immutable data branch has different bytes")
        commit = git("rev-parse", "FETCH_HEAD")
    else:
        # Keep source attribution in the commit message as well as in the release.
        git("commit", "--quiet", "-F", str(notes))
        commit = git("rev-parse", "HEAD")
        git("push", remote, f"{commit}:{ref}")
    tag_ref = "refs/tags/" + tag
    if not git("ls-remote", remote, tag_ref):
        git("push", remote, f"{commit}:{tag_ref}")
    git("fetch", "--no-tags", "--depth=1", remote, tag_ref)
    require(git("rev-parse", "FETCH_HEAD^{commit}") == commit, "The release tag points to another commit")
    return commit


def main():
    cfg = json.loads(CONFIG.read_text("utf8"))
    require(cfg["repository"] == REPOSITORY == os.environ.get("GITHUB_REPOSITORY"), "Unexpected repository")
    require(cfg["direct_release"] == "original-files-20261210-02" and cfg["data_branch"] == "archive-files-20261210-02", "Unexpected destination")
    manifest = Path(cfg["source_manifest"]).read_bytes()
    require(hashlib.sha256(manifest).hexdigest() == cfg["source_manifest_sha256"], "Pinned input release inventory changed")
    batch = json.loads(manifest)
    require(batch["repository"] == REPOSITORY and batch["tag"] == cfg["source_release"], "Unexpected input release")
    tag = cfg["direct_release"]
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        data = tmp / "data"
        data.mkdir()
        files = extract_bundles(cfg, batch, tmp, data)
        notes = tmp / "release-notes.md"
        lines = ["Individually downloadable original files", "", f"658 original paths are on the [{cfg['data_branch']} branch](https://github.com/{REPOSITORY}/tree/{cfg['data_branch']}). The three larger MAT files are attached to this release under their original filenames. DIRECT_READBACK.json lists the direct URLs and SHA-256 values for all 661 paths.", ""]
        for sid in cfg["sources"]:
            item = batch["sources"][sid]
            lines += [f"### {item['title']}", "", item["attribution"], "", f"License: [{item['license']}]({item['license_url']}). Original files and original bytes.", ""]
            lines.extend(f"- {url}" for url in item["source_urls"])
            lines.append("")
        notes.write_text("\n".join(lines), encoding="utf8")
        commit = data_commit(cfg, data, notes)
        existing = release_info(tag)
        if existing is None:
            gh("release", "create", tag, "--repo", REPOSITORY, "--verify-tag", "--title", "661 directly downloadable original files", "--notes-file", str(notes))
        info = json.loads(gh("release", "view", tag, "--repo", REPOSITORY, "--json", "isDraft,body,assets"))
        require(not info["isDraft"] and info["body"].strip() == notes.read_text("utf8").strip(), "Unexpected existing release or attribution")
        assets = {a["name"]: a for a in info["assets"]}
        expected_names = {f["path"] for f in files if f["attachment"]}
        require(set(assets) <= expected_names | {"DIRECT_READBACK.json"}, "Unexpected existing release attachments")
        for f in files:
            if f["attachment"]:
                name = f["path"]
                asset = assets.get(name)
                if asset is None:
                    gh("release", "upload", tag, "--repo", REPOSITORY, str(tmp / name))
                else:
                    require(asset["size"] == f["bytes"] and asset["digest"] == "sha256:" + f["sha256"], "Conflicting release attachment")
                base = f"https://github.com/{REPOSITORY}/releases/download/{tag}/"
                url = base + quote(name)
            else:
                full = f["source"] + "/" + f["path"]
                url = f"https://raw.githubusercontent.com/{REPOSITORY}/{commit}/" + quote(full, safe="/")
            f["url"] = url
            del f["attachment"]
        require(len(files) == cfg["public_paths"] and len({f["url"] for f in files}) == len(files), "Missing or repeated direct URL")
        with ThreadPoolExecutor(max_workers=12) as pool:
            list(pool.map(lambda f:verify_output(f["url"], f), files))
        obj = {"repository": REPOSITORY, "tag": tag, "data_branch": cfg["data_branch"], "data_commit": commit,
               "verification": "anonymous_full_body_sha256", "source_release": cfg["source_release"], "files": files}
        receipt = tmp / "DIRECT_READBACK.json"
        if "DIRECT_READBACK.json" in assets:
            gh("release", "download", tag, "--repo", REPOSITORY, "--pattern", receipt.name, "--dir", str(tmp))
            existing = json.loads(receipt.read_text("utf8"))
            require(all(existing.get(k) == v for k, v in obj.items()), "Existing receipt differs from this full public readback")
        else:
            obj["verified_utc"] = datetime.now(timezone.utc).isoformat()
            receipt.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
            gh("release", "upload", tag, "--repo", REPOSITORY, str(receipt))
        receipt_url = f"https://github.com/{REPOSITORY}/releases/download/{tag}/{receipt.name}"
        verify_output(receipt_url, {"bytes":receipt.stat().st_size,"sha256":hashlib.sha256(receipt.read_bytes()).hexdigest()})
        print("Verified all public direct URLs and the public receipt:", len(files), receipt_url, flush=True)


if __name__ == "__main__":
    main()

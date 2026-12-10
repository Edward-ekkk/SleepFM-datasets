"""Restore selected source files from the SleepFM GitHub Releases archive."""
import argparse
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import ssl
import sys
import tempfile
from urllib.error import URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from zipfile import ZipFile


DEFAULT_MANIFEST = Path(__file__).resolve().parents[1] / "catalog/cloud_archive/20261210/batch02.json"
REPO = "Edward-ekkk/SleepFM-datasets"
WINDOWS_DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³])", re.I)


def valid_relative(value):
    if not isinstance(value, str) or not value or "\\" in value or "\0" in value:
        raise ValueError(f"Invalid relative path: {value!r}")
    parts = value.split("/")
    if any(p in ("", ".", "..") or re.search(r'[<>:"|?*\x00-\x1f]', p) or
           p.endswith((" ", ".")) or WINDOWS_DEVICE.fullmatch(p.partition(".")[0].rstrip(" ")) for p in parts):
        raise ValueError(f"Invalid relative path: {value!r}")
    return PurePosixPath(value)


def checked_path(root, rel):
    candidate = root.joinpath(*valid_relative(rel).parts)
    if not candidate.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes destination: {rel!r}")
    return candidate


def check_identity(record):
    if (type(record["bytes"]) is not int or record["bytes"] < 0 or
            not re.fullmatch(r"[a-f0-9]{64}", record["sha256"])):
        raise ValueError("Invalid byte count or SHA-256 in manifest")


def verify(path, record):
    if path.stat().st_size != record["bytes"]:
        raise ValueError(f"Size mismatch: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as inp:
        for chunk in iter(lambda: inp.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != record["sha256"]:
        raise ValueError(f"SHA-256 mismatch: {path}")


def copy_checked(streams, path, record):
    digest = hashlib.sha256()
    length = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".restore-", delete=False) as out:
            scratch = Path(out.name)
            for stream in streams:
                with stream:
                    while chunk := stream.read(1024 * 1024):
                        length += len(chunk)
                        if length > record["bytes"]:
                            raise ValueError(f"More bytes than expected: {path}")
                        digest.update(chunk)
                        out.write(chunk)
        if length != record["bytes"] or digest.hexdigest() != record["sha256"]:
            raise ValueError(f"Size or SHA-256 mismatch: {path}")
        # link() publishes a complete file without replacing another writer's file.
        try:
            os.link(scratch, path)
        except FileExistsError:
            verify(path, record)
        except OSError:
            # Some removable and network filesystems have no hard links.
            # Open exclusively; roll back only the copy created by this process.
            try:
                dest = path.open("xb")
            except FileExistsError:
                verify(path, record)
            else:
                try:
                    with dest, scratch.open("rb") as source:
                        shutil.copyfileobj(source, dest, 1024 * 1024)
                    verify(path, record)
                except BaseException:
                    path.unlink(missing_ok=True)
                    raise
    finally:
        if scratch is not None:
            scratch.unlink(missing_ok=True)


def selected_files(manifest, sources, names):
    if manifest["repository"] != REPO or not re.fullmatch(r"[A-Za-z0-9_.-]+", manifest["tag"]):
        raise ValueError("Unexpected GitHub repository or Release tag")
    unknown = set(sources) - manifest["sources"].keys()
    if unknown:
        raise ValueError(f"Unknown source: {sorted(unknown)}")
    if names and len(set(sources)) != 1:
        raise ValueError("--file requires exactly one --source")
    wanted = set(names)
    found = set()
    selected = []
    all_paths = {}
    for row in manifest["files"]:
        sid = row["source"]
        valid_relative(sid)
        if len(PurePosixPath(sid).parts) != 1 or sid not in manifest["sources"]:
            raise ValueError(f"Invalid manifest source {sid!r}")
        if sources and sid not in sources:
            continue
        if not isinstance(row["paths"], list) or not row["paths"]:
            raise ValueError("Missing original paths")
        paths = list(dict.fromkeys(row["paths"]))
        for path in paths:
            valid_relative(path)
            key = (sid + "/" + path).casefold()
            if key in all_paths and all_paths[key] != (path, row["sha256"]):
                raise ValueError(f"Two outputs conflict: {sid}/{path}")
            all_paths[key] = (path, row["sha256"])
        if wanted:
            paths = [p for p in paths if p in wanted]
            found.update(paths)
        if not paths:
            continue
        check_identity(row)
        parts = row.get("parts")
        if parts:
            if not isinstance(parts, list) or "asset" in row or "member" in row:
                raise ValueError("Invalid multipart specification")
        else:
            valid_relative(row["member"])
            parts = [row["asset"]]
        for name in parts:
            if len(valid_relative(name).parts) != 1 or name not in manifest["assets"]:
                raise ValueError(f"Invalid Release asset {name!r}")
            check_identity(manifest["assets"][name])
        if "parts" in row and sum(manifest["assets"][name]["bytes"] for name in parts) != row["bytes"]:
            raise ValueError(f"Part sizes do not sum to the original: {sid}/{paths[0]}")
        selected.append((row, paths))
    if wanted - found:
        raise ValueError(f"Unknown original path(s): {sorted(wanted - found)}")
    if not selected:
        raise ValueError("No matching files")
    return selected


def direct_links(path, manifest):
    index = json.loads(path.read_text(encoding="utf-8-sig"))
    if index["repository"] != manifest["repository"]:
        raise ValueError("Direct-file index belongs to another repository")
    expected = {(row["source"], name): (row["bytes"], row["sha256"])
                for row in manifest["files"] for name in row["paths"]}
    links = {}
    for entry in index["files"]:
        key = (entry["source"], entry["path"])
        if key in links or expected.get(key) != (entry["bytes"], entry["sha256"]):
            raise ValueError(f"Direct-file identity mismatch: {key}")
        urls = [entry["url"]]
        if entry["origin_kind"] == "direct_file" and entry["origin_url"] not in urls:
            urls.append(entry["origin_url"])
        for url in urls:
            parsed = urlsplit(url)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError(f"Invalid public file URL: {url}")
        links[key] = urls
    if links.keys() != expected.keys():
        raise ValueError("Direct-file index is incomplete")
    return links


def download_original(urls, destination, row):
    for url in urls:
        try:
            request = Request(url, headers={"User-Agent": "SleepFM-public-restore", "Accept-Encoding": "identity"})
            with urlopen(request, timeout=120) as response:
                if response.status != 200:
                    raise ValueError(f"Expected a complete HTTP 200 response, received {response.status}")
                copy_checked((response,), destination, row)
            return True
        except (URLError, HTTPException, TimeoutError, ConnectionError, ssl.SSLError, ValueError) as exc:
            print(f"Could not verify {url}: {exc}", file=sys.stderr)
    return False


def restore(manifest, selected, output, cache, links=None):
    verified = {}
    base = f"https://github.com/{REPO}/releases/download/{quote(manifest['tag'], safe='')}/"

    def asset(name):
        if name not in verified:
            desc = manifest["assets"][name]
            path = checked_path(cache, desc["sha256"])
            if path.exists():
                verify(path, desc)
            else:
                request = Request(base + quote(name, safe=""), headers={"User-Agent": "SleepFM-public-restore"})
                copy_checked((urlopen(request, timeout=120),), path, desc)
            verified[name] = path
        return verified[name]

    for row, paths in selected:
        destinations = [checked_path(output, row["source"] + "/" + name) for name in paths]
        good = None
        for dest in destinations:
            if dest.exists():
                verify(dest, row)
                good = dest
        for name, dest in zip(paths, destinations):
            if dest.exists():
                continue
            if good:
                copy_checked((good.open("rb"),), dest, row)
            elif links and download_original(links[(row["source"], name)], dest, row):
                good = dest
                continue
            elif row.get("parts"):
                copy_checked((asset(part).open("rb") for part in row["parts"]), dest, row)
            else:
                with ZipFile(asset(row["asset"])) as archive:
                    matches = [entry for entry in archive.infolist() if entry.filename == row["member"]]
                    if len(matches) != 1 or matches[0].is_dir() or matches[0].file_size != row["bytes"]:
                        raise ValueError(f"Missing, duplicate or wrong-size ZIP member: {row['member']}")
                    copy_checked((archive.open(matches[0]),), dest, row)
            good = dest
        print(f"{row['sha256']}  {row['source']}/{paths[0]} ({len(paths)} path(s))")


def restore_individual_catalog(manifest, args):
    """Read the catalogs whose URLs point directly at unchanged original files."""
    if manifest.get("repository") != REPO:
        raise ValueError("Unexpected repository in the original-file catalog")
    available = {row["source"] for row in manifest["files"]}
    if set(args.source) - available or (args.file and len(set(args.source)) != 1):
        raise ValueError("Use an existing --source and select one source when using --file")
    selected = [row for row in manifest["files"]
                if (not args.source or row["source"] in args.source)
                and (not args.file or row["path"] in args.file)]
    if not selected or set(args.file) - {row["path"] for row in selected}:
        raise ValueError("No complete match for the selected source/files")
    outputs = set()
    for row in selected:
        check_identity(row)
        source = valid_relative(row["source"])
        if len(source.parts) != 1:
            raise ValueError("Invalid source name")
        name = str(source / valid_relative(row["path"]))
        if name.casefold() in outputs:
            raise ValueError(f"Duplicate output: {name}")
        outputs.add(name.casefold())
        if args.list:
            print(f"{name}\t{row['bytes']}\t{row['sha256']}")
            continue
        dest = checked_path(args.output, name)
        if dest.exists():
            verify(dest, row)
            continue
        urls = [row["url"]]
        if not args.archive_only and row.get("origin_kind", "direct_file") == "direct_file":
            origin = row.get("origin_url")
            if origin and origin not in urls:
                urls.append(origin)
        if any(urlsplit(url).scheme != "https" or not urlsplit(url).hostname or
               urlsplit(url).username or urlsplit(url).password for url in urls):
            raise ValueError(f"Invalid URL for {name}")
        if args.cache:
            cache = checked_path(args.cache, row["sha256"])
            if cache.exists():
                verify(cache, row)
            elif not download_original(urls, cache, row):
                raise ValueError(f"Could not restore {name}")
            copy_checked((cache.open("rb"),), dest, row)
        elif not download_original(urls, dest, row):
            raise ValueError(f"Could not restore {name}")
        print(f"{row['sha256']}  {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--archive-only", action="store_true", help="Read the archived assets instead of trying single-file URLs first")
    parser.add_argument("--source", action="append", default=[], help="Filter by source ID; repeatable")
    parser.add_argument("--file", action="append", default=[], help="Exact original path within one selected source")
    parser.add_argument("--list", action="store_true", help="List selected paths, original size and SHA-256")
    parser.add_argument("--output", type=Path, help="Directory in which to restore the original paths")
    parser.add_argument("--cache", type=Path, help="Optional reusable directory for verified Release assets")
    args = parser.parse_args()
    if not args.list and args.output is None:
        parser.error("--output is required when restoring")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    if manifest.get("files") and "path" in manifest["files"][0]:
        restore_individual_catalog(manifest, args)
        return
    selected = selected_files(manifest, args.source, args.file)
    if args.list:
        for row, paths in selected:
            for path in paths:
                print(f"{row['source']}/{path}\t{row['bytes']}\t{row['sha256']}")
        return
    links = None
    direct_index = args.manifest.with_name("direct_files.json")
    if not args.archive_only and direct_index.is_file():
        links = direct_links(direct_index, manifest)
    if args.cache:
        restore(manifest, selected, args.output, args.cache, links)
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".release-cache-", dir=args.output) as temp:
            restore(manifest, selected, args.output, Path(temp), links)


if __name__ == "__main__":
    main()

"""Restore and verify the original files listed in one source's download manifest."""
import argparse
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def verify_file(path, item):
    if path.stat().st_size != item["bytes"]:
        raise ValueError(f"Size mismatch for {path.name}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != item["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {path.name}")


def fetch_file(item, directory):
    name = item["name"]
    if not name or Path(name).name != name or name in {".", ".."} or any(c in name for c in ":/\\"):
        raise ValueError(f"Invalid manifest filename: {name!r}")
    url = item["source_url"]
    if urlsplit(url).scheme != "https":
        raise ValueError(f"Expected an HTTPS source URL for {name}")
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory / name
    if dest.exists():
        pointer = (f"version https://git-lfs.github.com/spec/v1\n"
                   f"oid sha256:{item['sha256']}\nsize {item['bytes']}\n").encode("ascii")
        if dest.stat().st_size != len(pointer) or dest.read_bytes() != pointer:
            verify_file(dest, item)
            return "verified existing"
    request = Request(url, headers={"User-Agent": "SleepFM-datasets source downloader"})
    partial = None
    try:
        with urlopen(request, timeout=90) as response:
            with tempfile.NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as output:
                partial = Path(output.name)
                size = 0
                while block := response.read(1024 * 1024):
                    size += len(block)
                    if size > item["bytes"]:
                        raise ValueError(f"Response exceeds manifest size for {name}")
                    output.write(block)
        verify_file(partial, item)
        partial.replace(dest)
        return "downloaded and verified"
    finally:
        if partial is not None:
            partial.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_directory", type=Path, help="Dataset folder containing the source download manifest")
    parser.add_argument("--output-dir", type=Path, help="Defaults to the source directory's data subfolder")
    parser.add_argument("--prefer-github", action="store_true", help="Try the public GitHub Release first, then the author URL")
    args = parser.parse_args()
    manifest = args.source_directory / "ORIGINALS_SOURCE_DOWNLOAD.json"
    directory = args.output_dir or args.source_directory / "data"
    for item in json.loads(manifest.read_text("utf8"))["files"]:
        if args.prefer_github and item.get("github_release_url"):
            try:
                result = fetch_file({**item, "source_url": item["github_release_url"]}, directory)
            except (OSError, HTTPException, ValueError) as error:
                print(f"{item['name']}: GitHub restore failed ({error}), trying the author URL", file=sys.stderr)
            else:
                print(f"{item['name']}: {result}", flush=True)
                continue
        print(f"{item['name']}: {fetch_file(item, directory)}", flush=True)


if __name__ == "__main__":
    main()

"""Replay all 33 member pairs using RARLAB's UnRAR in print-to-stdout mode.

This path avoids a RAR5 decoder error observed with libarchive on O17.
Use the two original files, not separate extracted members. Outputs contain
no EDF patient fields, absolute timestamps, member paths or raw signals.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"round100"))
sys.path.insert(0, str(HERE.parent/"round101"))
from inspect_psg import samples, read_scores, require
from read_psg import check_archive, decode_native, views_from_native
from check_clock import compare


def stream_blocks(pipe, count):
    while count:
        n = min(count, 1024*1024)
        block = pipe.read(n)
        require(len(block) == n, "Truncated UnRAR stream")
        yield block
        count -= n


def process(path, program, spec, group, visit=None):
    """Yield the two views, clock and transient arrays. Fully exhaust before accepting."""
    path = path.resolve()
    check_archive(path, spec)
    cmd = [str(program), "p", "-inul", "-p-", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as proc:
        try:
            members = spec["index"]["members"]
            require(len(members) == 2*len(group["records"]), "Pair count mismatch")
            for j, ref in enumerate(group["records"]):
                edf, xml = members[2*j:2*j+2]
                require(edf["format"] in ("none",".edf") and xml["format"] == ".xml", "Pair layout mismatch")
                blocks = stream_blocks(proc.stdout, edf["raw"])
                hdr, raw, digest = decode_native(blocks, edf, ref)
                scores = b"".join(stream_blocks(proc.stdout, xml["raw"]))
                require(sha256(scores).hexdigest() == ref["xml_sha256"], "Incorrect XML pairing")
                stages, events = read_scores(scores)
                require(len(stages) == ref["epoch_count"], "Unexpected staging length")
                ch = hdr["channels"]["SpO2"]
                oxygen = samples(raw["SpO2"].reshape(-1), ch)
                clock = dict(key=ref["key"], signal_sha256=digest, hz=ch["hz"],
                             **compare(oxygen, ch["hz"], scores))
                views = list(views_from_native(hdr, raw, digest, events, ref))
                if visit is not None:
                    visit(hdr, raw, ref, views)
                yield views, clock
            require(proc.stdout.read(1) == b"", "Unexpected extra data")
            require(proc.wait() == 0, "UnRAR integrity test failed")
        finally:
            if proc.poll() is None:
                proc.kill()


def run(archives, program, progress=False):
    specs = json.loads((HERE.parent/"round100/ranges.json").read_text(encoding="utf8"))
    groups = json.loads((HERE.parent/"round100/paired.json").read_text(encoding="utf8"))["sources"]
    results = []
    for path, spec, group in zip(archives, specs, groups, strict=True):
        for views, clock in process(path, program, spec, group):
            results.append(dict(views=[row[0] for row in views], clock=clock))
            if progress:
                print(clock["key"], file=sys.stderr, flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csa", type=Path)
    parser.add_argument("osa", type=Path)
    parser.add_argument("--unrar", default="unrar")
    args = parser.parse_args()
    print(json.dumps(run([args.csa, args.osa], args.unrar), allow_nan=False, indent=2))

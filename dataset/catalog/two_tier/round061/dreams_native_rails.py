"""Count belt range endpoints in native EDFs. Output contains counts, not waveforms."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from ctypes import c_char
from hashlib import md5, sha256
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

import libarchive
import numpy as np


URL = "https://zenodo.org/records/2650142/files/DatabaseApnea.rar"
SIZE = 753410643
CHUNK = 8 * 1024**2
ARCHIVE_SHA = "64643e125229fb0ff23188ffdb474a57437f9f98ad4e8f3e8e1dd22dff53f720"
NATIVE_QC_SHA = "ae552520904fd29a4a15d0e08b658a4214204baa7576039f89ea08d5842a17c0"


def fetch(start):
    end = min(SIZE, start + CHUNK) - 1
    req = Request(f"{URL}?download=1&offset={start}", headers={
        "Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"})
    for attempt in range(3):
        try:
            with urlopen(req, timeout=90) as r:
                if r.status != 206 or r.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}":
                    raise ValueError("Unexpected range from source archive")
                body = r.read(end - start + 2)
                if len(body) != end - start + 1:
                    raise OSError("Incomplete range")
                return body
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def download_archive():
    buf = bytearray(SIZE)
    full, publisher = sha256(), md5()
    starts = list(range(0, SIZE, CHUNK))
    with ThreadPoolExecutor(3) as pool:
        pending = {}
        for i, start in enumerate(starts):
            for offset in starts[i:i+3]:
                if offset not in pending:
                    pending[offset] = pool.submit(fetch, offset)
            block = pending.pop(start).result()
            full.update(block)
            publisher.update(block)
            buf[start:start+len(block)] = block
    if full.hexdigest() != ARCHIVE_SHA or publisher.hexdigest() != "23ec310893ba234e008ff353c6253160":
        raise ValueError("Archive hash mismatch")
    return (c_char * SIZE).from_buffer(buf)


class Member:
    def __init__(self, entry):
        self.blocks = iter(entry.get_blocks(1024**2))
        self.buffer = bytearray()

    def read(self, count):
        while len(self.buffer) < count:
            block = next(self.blocks, None)
            if block is None:
                break
            self.buffer.extend(block)
        result = self.buffer[:count]
        del self.buffer[:count]
        return result


def read_exact(stream, count):
    data = stream.read(count)
    if len(data) != count:
        raise ValueError(f"Expected {count} bytes from the native EDF stream, got {len(data)}")
    return data


def read_edf(stream, fixed, source_by_hash):
    channels = int(fixed[252:256])
    head = read_exact(stream, 256 * channels)
    digest = sha256(fixed + head)
    nrecords = int(fixed[236:244])
    record_seconds = float(fixed[244:252])
    assert record_seconds.is_integer()
    record_seconds = int(record_seconds)
    duration = nrecords * record_seconds
    assert len(head)+256 == int(fixed[184:192])

    def field(column, width, parse=str):
        start = column * channels
        return [parse(head[start+i*width:start+(i+1)*width].decode("ascii").strip()) for i in range(channels)]

    labels = field(0,16)
    lower, upper = field(120,8,int), field(128,8,int)
    samples = field(216,8,int)
    width = sum(samples)
    lead = {role: labels.index(name) for role,name in [("Thor","VTH"),("Abdo","VAB")]}
    hits = {role: np.empty(duration, dtype=np.int32) for role in lead}
    fs = {}
    for role, channel in lead.items():
        fs[role], remainder = divmod(samples[channel], record_seconds)
        assert remainder == 0 and upper[channel] > lower[channel]
    for i in range(0,nrecords,128):
        size = min(128,nrecords-i)
        body = read_exact(stream, size*width*2)
        digest.update(body)
        digital = np.frombuffer(body,dtype="<i2").reshape(size,width)
        lo, hi = i*record_seconds,(i+size)*record_seconds
        for role, channel in lead.items():
            offset = sum(samples[:channel])
            vals = digital[:,offset:offset+samples[channel]].reshape(-1,fs[role])
            hits[role][lo:hi] = ((vals<=lower[channel]) | (vals>=upper[channel])).sum(axis=1)
    ref = source_by_hash[digest.hexdigest()]
    assert ref["duration_seconds"] == duration
    starts = np.arange(900,duration-900-80+1,10)
    row = dict(record_id=ref["record_id"],edf_sha256=digest.hexdigest(),duration_seconds=duration,
               geometric_contexts=len(starts),belts={})
    max_affected = np.zeros(len(starts),bool)
    for role,h in hits.items():
        original = next(c for c in ref["channels"] if c["role"]==role)
        assert h.sum() == original["adc_rail_samples"] and fs[role] == original["native_sampling_hz"]
        prefix = np.r_[0,np.cumsum(h,dtype=np.int64)]
        measured = prefix[starts+80] - prefix[starts]
        denom = 80*fs[role]
        max_affected |= measured > 0
        row["belts"][role] = dict(native_hz=fs[role],whole_night_endpoint_samples=int(h.sum()),
            contexts_with_any_endpoint=int((measured>0).sum()),contexts_at_least_half_samples_on_endpoints=int((2*measured>=denom).sum()),
            contexts_all_samples_on_endpoints=int((measured==denom).sum()))
    row["contexts_with_any_endpoint_on_either_belt"] = int(max_affected.sum())
    row["contexts_with_no_endpoint_on_either_belt"] = int((~max_affected).sum())
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native_qc",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--archive",type=Path,help="Use a locally held copy of the unchanged original RAR")
    args = parser.parse_args()
    qc = args.native_qc.read_bytes()
    assert sha256(qc).hexdigest() == NATIVE_QC_SHA
    catalog = {r["edf_sha256"]:r for r in json.loads(qc)["records"]}
    if args.archive:
        h = sha256()
        with args.archive.open("rb") as f:
            for block in iter(lambda:f.read(CHUNK),b""):
                h.update(block)
        assert h.hexdigest() == ARCHIVE_SHA
        reader = libarchive.file_reader(str(args.archive))
    else:
        buffer = download_archive()
        reader = libarchive.memory_reader(buffer)
    rows = []
    with reader as archive:
        for entry in archive:
            if not entry.pathname.lower().endswith(".edf"):
                continue
            member = Member(entry)
            fixed = read_exact(member,256)
            assert fixed[:8].strip()==b"0"
            row = read_edf(member,fixed,catalog)
            assert member.read(1)==b"" and entry.pathname==row["record_id"]+".edf"
            rows.append(row)
            print(row["record_id"],row["geometric_contexts"],flush=True)
    assert {r["edf_sha256"] for r in rows} == set(catalog) and len(rows)==12
    rows.sort(key=lambda r:int(r["record_id"].removeprefix("excerpt")))
    result=dict(source=URL,archive_bytes=SIZE,archive_sha256=ARCHIVE_SHA,
                prior_native_qc_sha256=NATIVE_QC_SHA,context_seconds=80,stride_seconds=10,edge_margin_seconds=900,
                training_nights_added=0,records=rows)
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    main()

"""Read original UKE RespDB numeric buffers without executing pickle callables.

Only the audited protocol-4 DataFrame layout is accepted. The opcode signature
covers dtype, endianness, block placement, memory order, index and column names.
Frames are transport chunks and the row count may vary. Changes to the pandas
serialization schema require a fresh review.
"""
import hashlib
import json
from pathlib import Path
import pickletools
import sqlite3

import numpy as np


def open_readonly(path):
    connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    connection.execute("PRAGMA query_only=ON")
    connection.execute("PRAGMA trusted_schema=OFF")
    return connection


def fingerprint(tokens):
    signature = json.dumps(tokens, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(signature).hexdigest()


def decode_signal(blob):
    if not 0 < len(blob) <= 16 * 1024 * 1024:
        raise ValueError("Unsupported RespDB signal size")
    ops = []
    arrays = []
    tokens = []
    range_index = False
    for opcode, value, offset in pickletools.genops(blob):
        name = opcode.name
        if name == "FRAME":
            continue
        idx = len(ops)
        if idx >= 300:
            raise ValueError("Unexpected DataFrame serialization length")
        ops.append((name, value))
        if idx == 187 and value == 'RangeIndex':
            range_index = True
        if idx in (51, 201 if range_index else 207):
            if name not in ("BININT", "BININT1", "BININT2") or not 0 < value < 1_000_000:
                raise ValueError("Invalid native array length")
            tokens.append(("ROW_COUNT",))
        elif name in ("BINBYTES","SHORT_BINBYTES","BINBYTES8") and idx in (81, 232):
            tokens.append(("NUMERIC_BUFFER",))
            arrays.append(value)
        elif isinstance(value, bytes):
            if len(value) > 8: raise ValueError("Unsupported numeric layout")
            tokens.append((name, value.hex()))
        else:
            tokens.append((name,value))
    if offset+1 != len(blob) or name != "STOP":
        raise ValueError("Trailing bytes or malformed stream")
    layout = fingerprint(tokens)
    if layout not in LAYOUTS:
        raise ValueError(f"Unreviewed RespDB DataFrame serialization {layout}")
    count = ops[51][1]
    if ops[201 if range_index else 207][1] != count or len(arrays[0])!=count*24:
        raise ValueError("Data and index lengths differ from the declared shape")
    if not range_index and len(arrays[1])!=count*8:
        raise ValueError("Invalid integer index buffer")
    block = np.frombuffer(arrays[0], dtype="<f8").reshape((3,count), order=LAYOUTS[layout])
    return {"amplitude":block[0], "time":block[1], "beam_on":block[2],
            "source_index":np.arange(count,dtype="<i8") if range_index else np.frombuffer(arrays[1], dtype="<i8")}


def read_respdb_signal(database, signal_id):
    """Read one unprocessed trace by its integer signal-table ID."""
    from contextlib import closing

    with closing(open_readonly(database)) as connection:
        row = connection.execute("SELECT df_signal FROM signal WHERE id=?", (signal_id,)).fetchone()
    if row is None: raise KeyError(signal_id)
    return decode_signal(row[0])


LAYOUTS = {
    "1aada3d1d4fba217d62bc4eee89c5a4a24f00ed85609dbbe0ef36418f54d2487": "C",  # Int64Index
    "5217445610f49ed746162803f249ff7653493e347fd75930fc238867e5374116": "C",  # RangeIndex
}

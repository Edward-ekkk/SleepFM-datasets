"""Lossless sequential EDF loading for the unchanged, prespecified exporter.

Only the storage access pattern changes. A fresh full-night equality check must
pass before the full run. Completed per-night receipts remain authoritative.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import signal
import sys
import time
from functools import partial
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import export_short_rails as exporter

HERE = Path(__file__).resolve().parent
ORIGINAL_LAYOUT = exporter.a.edf_layout


def memory_available():
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):
            return int(line.split()[1]) * 1024
    raise RuntimeError('No MemAvailable measurement')


def sequential_layout(path):
    header, nr, seconds, fields, counts, mapped = ORIGINAL_LAYOUT(path)
    header_bytes = int(header[184:192])
    count = nr * sum(counts)
    needed = count * 2
    assert needed * 4 < memory_available(), 'Insufficient RAM for two bounded EDF buffers'
    mapped._mmap.close()
    del mapped
    with Path(path).open('rb', buffering=0) as stream:
        stream.seek(header_bytes)
        raw = np.fromfile(stream, dtype='<i2', count=count)
    assert raw.size == count
    return header, nr, seconds, fields, counts, raw.reshape(nr, sum(counts))


def verify_one_night():
    task = exporter.select('sample')[0]
    rid = task[0]['record_id']
    prior = exporter.a.load(HERE / 'private' / rid / 'receipt.json')
    scratch = HERE / 'io_verification'
    scratch.mkdir(exist_ok=True)
    exporter.a.edf_layout = sequential_layout
    exporter.HERE = scratch
    before = time.monotonic()
    try:
        new = exporter.export(task)
    finally:
        exporter.HERE = HERE
    assert new['output_sha256'] == prior['output_sha256']
    assert new['counts'] == prior['counts'] and new['policy'] == prior['policy']
    assert new['source_binding'] == prior['source_binding']
    result = dict(status='pass', original_exporter_sha256=exporter.sha(HERE / 'export_short_rails.py'),
                  io_launcher_sha256=exporter.sha(Path(__file__)),
                  full_night_output_file_hashes_equal=True,
                  compared_files=list(new['output_sha256']),
                  full_source_binding_equal=True, all_policy_and_count_fields_equal=True,
                  edf_segments=new['counts']['edf_segments'],
                  native_pressure_samples_verified=new['counts']['native_pressure_samples_verified'],
                  elapsed_seconds=time.monotonic() - before,
                  memory_available_bytes=memory_available(),
                  completed_utc=datetime.now(timezone.utc).isoformat(),
                  change='Original EDF metadata parsing and all export logic retained; each EDF payload is loaded sequentially into one NumPy array instead of demand paging the strided memmap.')
    exporter.write(HERE / 'io_equivalence.json', result)
    print(json.dumps(result, indent=2), flush=True)


def stop_owned(pids):
    expected = str(HERE / 'export_short_rails.py')
    identity = []
    for pid in pids:
        proc = Path('/proc') / str(pid)
        if not proc.exists():
            continue
        command = proc.joinpath('cmdline').read_bytes().replace(b'\0', b' ').decode()
        assert expected in command and '--scope full' in command, (pid, 'ownership mismatch')
        stat = proc.joinpath('stat').read_text()
        identity.append(dict(pid=pid, command=command, stat_start_ticks=int(stat.split()[21])))
    completed = sorted(p.parent.name for p in (HERE / 'private').glob('*/receipt.json'))
    exporter.write(HERE / 'io_transition.private.json', dict(owned_processes=identity, completed_record_ids=completed,
                   transition_utc=datetime.now(timezone.utc).isoformat()))
    for entry in reversed(identity):
        try:
            os.kill(entry['pid'], signal.SIGTERM)
        except ProcessLookupError:
            pass
    # Wait for kernel reads to complete before starting any replacement writer.
    while any((Path('/proc') / str(v['pid'])).exists() for v in identity):
        alive = []
        for entry in identity:
            stat = Path('/proc') / str(entry['pid']) / 'stat'
            if stat.exists() and stat.read_text().split()[2] != 'Z':
                alive.append(entry['pid'])
        if not alive:
            break
        time.sleep(1)
    exporter.write(HERE / 'io_transition.json', dict(status='pass', stopped_owned_processes=len(identity),
                   completed_receipts_preserved=len(completed), unrelated_processes_touched=False,
                   io_launcher_sha256=exporter.sha(Path(__file__)), completed_utc=datetime.now(timezone.utc).isoformat()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--stop-owned-pids', nargs='*', type=int, default=[])
    args = parser.parse_args()
    if args.verify:
        verify_one_night()
    if args.stop_owned_pids:
        assert exporter.a.load(HERE / 'io_equivalence.json')['status'] == 'pass'
        stop_owned(args.stop_owned_pids)
    if args.run:
        check = exporter.a.load(HERE / 'io_equivalence.json')
        assert check['status'] == 'pass' and check['io_launcher_sha256'] == exporter.sha(Path(__file__))
        exporter.a.edf_layout = sequential_layout
        exporter.ProcessPoolExecutor = partial(ProcessPoolExecutor, mp_context=multiprocessing.get_context('fork'))
        sys.argv = [str(HERE / 'export_short_rails.py'), '--scope', 'full', '--workers', '2']
        exporter.main()
        exporter.write(HERE / 'io_completion.json', dict(status='pass', full_nights=249, workers=2,
                       io_launcher_sha256=exporter.sha(Path(__file__)), io_equivalence_sha256=exporter.sha(HERE / 'io_equivalence.json'),
                       completed_utc=datetime.now(timezone.utc).isoformat()))


if __name__ == '__main__':
    main()

"""Read the two separate peak-position sequences from Berlin OSF XSBHW."""
from pathlib import Path
import argparse
import json
import hashlib
import re

MANIFEST = Path(__file__).resolve().with_name('pulse.json')


def parse(raw):
    """Return the declared segment count and two independent lists, preserving blanks."""
    lines = raw.decode('ascii').splitlines()
    if len(lines) < 7 or not all(term in lines[k] for k, term in enumerate(
            ('pwp and r-peak', 'number of sps', '256 Hz', 'r-peak', 'pwp', 'not matched', '--'))):
        raise ValueError('Unexpected file header')
    count = int(lines[1].split('=')[1])
    peaks, pulse = [], []
    for line in lines[7:]:
        if not line.strip():
            continue
        a, b = line.split('\t')
        peaks.append(int(a) if a.strip() else None)
        pulse.append(int(b) if b.strip() else None)
    return count, peaks, pulse


def verify(raw, entry):
    if len(raw) != entry['size'] or hashlib.sha256(raw).hexdigest() != entry['sha256']:
        raise ValueError('File length or SHA-256 mismatch')
    count, ecg, wrist = parse(raw)
    stats = dict(sps=count, first_column=sum(x is not None for x in ecg),
                 second_column=sum(x is not None for x in wrist), starts_at_zero=ecg.count(0))
    for key, value in stats.items():
        if key in entry and entry[key] != value:
            raise ValueError('Count mismatch for ' + key)
    return stats


def download(entry):
    import requests
    if not re.fullmatch(r'https://osf\.io/download/[a-z0-9]+/', entry['url']):
        raise ValueError('Unexpected OSF link')
    storage = entry['storage_url']
    if not re.fullmatch(r'https://files\.osf\.io/v1/resources/xsbhw/providers/osfstorage/[a-f0-9]{24}', storage):
        raise ValueError('Unexpected OSF storage URL')
    for url in (entry['url'], storage):
        try:
            with requests.get(url, timeout=(8, 20), stream=True) as r:
                r.raise_for_status()
                return r.raw.read(entry['size'] + 1, decode_content=True)
        except (requests.Timeout, requests.ConnectionError):
            if url == storage:
                raise
        except requests.HTTPError as exc:
            if url == storage or exc.response.status_code not in (500, 502, 503, 504):
                raise


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--file', type=Path, help='Original local SLnnn.dat')
    mode.add_argument('--sample', help='Download one file from OSF by basename, e.g. SL003.dat')
    args = ap.parse_args()
    name = args.sample or args.file.name
    entry = next(f for f in json.loads(MANIFEST.read_text(encoding='utf-8'))['files']
                 if f['name'] == name)
    if args.sample:
        raw = download(entry)
    else:
        raw = args.file.read_bytes()
    print(name, verify(raw, entry))

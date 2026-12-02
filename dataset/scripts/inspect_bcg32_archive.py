"""Bounded official ZIP inventory and representative CSV headers; no admission.

Save https://api.figshare.com/v2/articles/26013157 as figshare_26013157.json
in a candidate directory outside experiment_ready. Pass that directory using
--metadata-dir. The recipe writes bcg32_archive_inventory.json there and stops
on HTTP or parse errors. Prefix hashes do not verify entire CSV members.
"""
from pathlib import Path
from collections import Counter
import io, json, hashlib, urllib.request, zipfile

import argparse
p = argparse.ArgumentParser()
p.add_argument('--metadata-dir', type=Path, required=True, help='Directory containing official figshare_26013157.json; writes candidate evidence only')
OUT = p.parse_args().metadata_dir
META = json.loads((OUT / 'figshare_26013157.json').read_text(encoding='utf-8'))
FILE = META['files'][0]
SIZE = FILE['size']
URL = FILE['download_url']

class Remote(io.RawIOBase):
    def __init__(self):
        self.pos = 0
        self.etag = None
        self.receipts = []
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, n, whence=0):
        self.pos = n if whence == 0 else self.pos+n if whence == 1 else SIZE+n
        assert 0 <= self.pos <= SIZE
        return self.pos
    def read(self, n=-1):
        n = min(SIZE-self.pos, n if n >= 0 else SIZE-self.pos)
        if n == 0: return b''
        assert 0 < n <= 16*1024*1024
        start = self.pos
        end = start+n-1
        headers = {'Range': f'bytes={start}-{end}'}
        if self.etag: headers['If-Match'] = self.etag
        with urllib.request.urlopen(urllib.request.Request(URL, headers=headers), timeout=45) as r:
            assert r.status == 206
            assert r.headers.get('Content-Range') == f'bytes {start}-{end}/{SIZE}'
            tag = r.headers.get('ETag')
            assert tag and (self.etag is None or tag == self.etag)
            self.etag = tag
            b = r.read(n+1)
        assert len(b) == n
        self.pos += n
        self.receipts.append({'start': start, 'bytes': n, 'sha256': hashlib.sha256(b).hexdigest()})
        return b

remote = Remote()
out = {'status': 'BOUNDED_ARCHIVE_INVENTORY_ONLY_NOT_ADMITTED', 'source_url': URL,
       'archive_bytes': SIZE, 'official_MD5': FILE['computed_md5'],
       'full_archive_MD5_verified': False, 'full_waveform_QC_performed': False,
       'admitted_event_records': 0}
try:
    with zipfile.ZipFile(remote) as z:
        infos = z.infolist()
        out['members'] = [{'name': i.filename, 'uncompressed_bytes': i.file_size,
            'compressed_bytes': i.compress_size, 'CRC32': i.CRC} for i in infos]
        out['extensions'] = dict(Counter(Path(i.filename).suffix.lower() for i in infos if not i.is_dir()))
        out['CSV_header_probes'] = []
        for kind in ('BCG', 'RR', 'resp'):
            matches = [i for i in infos if i.filename.endswith('.csv') and f'/{kind}/' in i.filename]
            if not matches: continue
            member = matches[0]
            with z.open(member) as f: b = f.read(2048)
            # Only the header is published; data rows remain private and unprinted.
            header = b.splitlines()[0].decode('utf-8-sig')
            out['CSV_header_probes'].append({'kind': kind, 'members_with_directory': len(matches),
                'member': member.filename, 'header': header, 'prefix_sha256': hashlib.sha256(b).hexdigest(),
                'prefix_bytes': len(b), 'full_member_decoded': False, 'full_member_CRC_verified': False})
except Exception as e:
    out['status'] = 'ACCESS_OR_PARSE_HOLD_NOT_ADMITTED'
    out['error'] = f'{type(e).__name__}: {e}'
finally:
    out['ETag'] = remote.etag
    out['range_receipts'] = remote.receipts
    (OUT / 'bcg32_archive_inventory.json').write_text(json.dumps(out, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in out.items() if k not in ('members','range_receipts')}, indent=2))

"""Acquire unchanged native respiration members, not the 429 MB complete archive."""
import argparse, hashlib, json, shutil, urllib.error, urllib.request, zipfile
from pathlib import PurePosixPath
from inspect_sonata_archive import VersionedRange
from stage_two_tier_payloads import REPO, dump, sha


class RetryRange(VersionedRange):
    """Retry one failed network range in place; never restart completed members."""
    def read(self, n=-1):
        for attempt in range(2):
            try:
                return super().read(n)
            except (OSError, urllib.error.URLError) as exc:
                if attempt:
                    raise
                print('Retrying one unchanged byte range:', type(exc).__name__, flush=True)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--expand', action='store_true'); args = parser.parse_args()
    out = REPO/'dataset/catalog/two_tier/round018'; cache = REPO/'private_cache/two_tier_round018/STILLNESS2025'
    snapshot = json.loads((out/'STILLNESS2025_primary.json').read_text('utf8'))
    inventory = json.loads((out/'STILLNESS2025_inventory.json').read_text('utf8'))
    pilot = ['P01', 'P08', 'P16']
    subjects = [f'P{i:02d}' for i in range(1,17)] if args.expand else pilot
    if args.expand:
        audit = json.loads((out/'STILLNESS2025_native_audit.json').read_text('utf8'))
        assert set(pilot).issubset({r['participant'] for r in audit['records']})
        assert all(r['reader_source_values_equal'] for r in audit['records'])
    metadata = ['data_dictionary_respiration.tsv', 'data_dictionary_summary.tsv', 'standstill_segments.tsv',
                'standstill_segments_dictionary.tsv', 'codes_motion_state.tsv', 'codes_body_position.tsv',
                'sensor_provenance.tsv', 'sensor_provenance_dictionary.tsv']
    chosen = [m for m in inventory['members'] if
              (m['name'].split('/')[-1] in ('respiration.csv','summary.csv') and m['name'].split('/')[-2] in subjects)
              or m['name'] in ['Stillness2025/metadata/'+n for n in metadata]]
    # Leave space for the concurrently acquired handcycling members and their LFS cache.
    new_bytes = sum(m['bytes'] for m in chosen if not (cache/m['name']).exists())
    if shutil.disk_usage(REPO).free < 1_000_000_000 + 2*new_bytes + 1_450_000_000:
        raise RuntimeError('Insufficient reserve including outstanding handcycling publication')
    checks = {}
    for line in (cache/'SHA256SUMS.txt').read_text('utf8').splitlines():
        if len(line)>66:
            digest, name = line.split(maxsplit=1); checks[name.lstrip('*').removeprefix('./')] = digest
    f = next(f for f in snapshot['files'] if f['key'].endswith('.zip'))
    def check_version():
        with urllib.request.urlopen('https://zenodo.org/api/records/21964815', timeout=40) as response: now=json.load(response)
        actual = next(x for x in now['files'] if x['key']==f['key'])
        assert all(actual[k]==f[k] for k in ['id','key','size','checksum'])
    check_version()
    dest = out/'STILLNESS2025_download_manifest.json'
    report = json.loads(dest.read_text('utf8')) if dest.exists() else {'files':[], 'fixed_pilot':pilot}
    report['metadata_unchanged_after_current_attempt'] = False
    report['status'] = 'ACQUIRING'
    dump(dest, report)
    existing = {x['member']:x for x in report['files']}
    remote = RetryRange(f['links']['self'], f['size'])
    with zipfile.ZipFile(remote) as z:
        for m in chosen:
            name = m['name']; parts = PurePosixPath(name).parts
            assert '..' not in parts and not PurePosixPath(name).is_absolute()
            p = cache/name
            if name in existing and p.exists():
                assert sha(p)==existing[name]['sha256']; continue
            p.parent.mkdir(parents=True, exist_ok=True)
            try:
                b = z.read(name) # complete member read verifies the ZIP CRC
            except Exception as exc:
                report.update(status='PARTIAL_ACQUISITION_HOLD', failed_member=name, error=str(exc))
                report.setdefault('range_receipts', []).extend(remote.receipts)
                dump(dest, report)
                raise
            assert len(b)==m['bytes']
            digest = hashlib.sha256(b).hexdigest()
            expected = checks.get(name) or checks.get(name.removeprefix('Stillness2025/'))
            if expected is None or digest != expected:
                raise ValueError('Official member SHA256 absent or mismatched: '+name)
            if p.exists():
                assert sha(p)==digest
            else:
                p.write_bytes(b)
            record = {'member':name, 'bytes':len(b), 'sha256':digest, 'member_crc32':m['crc32'],
                      'member_crc_verified':True, 'publisher_member_sha256_verified':True,
                      'cache_path':p.relative_to(REPO).as_posix(), 'source_url':f['links']['self'],
                      'parent_full_md5_verified':False}
            report['files'].append(record); existing[name]=record
            dump(dest, report); print('COMPLETE', name, len(b), flush=True)
    check_version()
    report.update(metadata_unchanged_after_current_attempt=True, status='COMPLETE_SELECTED_MEMBERS', parent_full_md5_verified=False,
                  acquired_respiration_records=sum(x['member'].endswith('/respiration.csv') for x in report['files']))
    report.setdefault('range_receipts', []).extend(remote.receipts)
    dump(dest, report)


if __name__=='__main__': main()

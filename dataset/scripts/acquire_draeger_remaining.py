"""Expand the Dräger stratum only after the fixed three-export pilot passed."""
import concurrent.futures as cf
import hashlib
import json
import shutil
import urllib.request
from stage_two_tier_payloads import REPO, dump, sha


def main():
    out = REPO / 'dataset/catalog/two_tier/round031'
    a = json.loads((out / 'DRAEGER_EIT_native_audit.json').read_text('utf8'))
    assert a['acquired_export_files'] == 3
    assert all(f['every_frame_and_field_independent_decode_equal'] for f in a['files'])
    old = json.loads((out / 'DRAEGER_EIT_pilot_manifest.json').read_text('utf8'))
    primary = json.loads((out / 'ZENODO_17423608_primary.json').read_text('utf8'))
    assert primary['metadata']['license']['id'] == 'cc-by-4.0'
    have = {f['name'] for f in old['files']}
    new = sorted([f for f in primary['files'] if f['key'].startswith('draeger_') and f['key'] not in have], key=lambda f: f['key'])
    assert len(new) == 3
    pending_lfs = sum(f['bytes'] for f in old['files']) + 12288000
    assert shutil.disk_usage(REPO).free > 1024**3 + 2 * sum(f['size'] for f in new) + pending_lfs
    cache = REPO / 'private_cache/two_tier_round031/EITPROCESSING'
    def fetch(f):
        path = cache / f['key']; errors = []
        for attempt in range(2):
            try:
                if path.exists(): body = path.read_bytes()
                else:
                    with urllib.request.urlopen(f['links']['self'], timeout=40) as response:
                        body = response.read(f['size'] + 1)
                assert len(body) == f['size'] and hashlib.md5(body).hexdigest() == f['checksum'].split(':')[1]
                if not path.exists():
                    assert shutil.disk_usage(REPO).free - len(body) > 1024**3
                    path.write_bytes(body)
                return {'name': f['key'], 'source_url': f['links']['self'], 'bytes': len(body),
                        'official_md5': f['checksum'], 'official_md5_verified': True,
                        'sha256': sha(path), 'cache_path': path.relative_to(REPO).as_posix()}
            except Exception as e:
                errors.append({'attempt': attempt + 1, 'type': type(e).__name__, 'message': str(e)})
        return {'name': f['key'], 'HOLD': errors}
    with cf.ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(fetch, new))
    manifest = {**old, 'selection_rule': 'All six Dräger exports after fixed first/lower-middle/last device-stratum pilot passed; Sentec/Timpel not yet acquired.',
                'files': sorted(old['files'] + [f for f in results if 'HOLD' not in f], key=lambda f: f['name']),
                'holds': [f for f in results if 'HOLD' in f], 'pilot_files_reused': 3}
    dump(out / 'DRAEGER_EIT_full_download_manifest.json', manifest)
    print(json.dumps({'files': len(manifest['files']), 'holds': manifest['holds'], 'new_exports': len(results) - len(manifest['holds'])}), flush=True)


if __name__ == '__main__':
    main()

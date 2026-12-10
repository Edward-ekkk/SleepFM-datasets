"""Both available Sentec recordings, each stored in two source files; not four people."""
import concurrent.futures as cf
import hashlib
import json
import shutil
import urllib.request
from stage_two_tier_payloads import REPO, dump, sha


def main():
    out = REPO / 'dataset/catalog/two_tier/round032'
    primary = json.loads((REPO / 'dataset/catalog/two_tier/round031/ZENODO_17423608_primary.json').read_text('utf8'))
    assert primary['metadata']['license']['id'] == 'cc-by-4.0'
    files = sorted([f for f in primary['files'] if f['key'].startswith('sentec_')], key=lambda f: f['key'])
    assert [f['key'] for f in files] == ['sentec_healthy_volunteer_' + s + '.zri' for s in ['1a', '1b', '2a', '2b']]
    total = sum(f['size'] for f in files)
    assert shutil.disk_usage(REPO).free >= 1024**3 + 2 * total + 8 * 1024**2
    cache = REPO / 'private_cache/two_tier_round032/EITPROCESSING'; cache.mkdir(parents=True, exist_ok=True)
    def fetch(f):
        path = cache / f['key']; errors = []
        for attempt in range(2):
            try:
                if path.exists(): body = path.read_bytes()
                else:
                    with urllib.request.urlopen(f['links']['self'], timeout=40) as response: body = response.read(f['size'] + 1)
                assert len(body) == f['size'] and hashlib.md5(body).hexdigest() == f['checksum'].split(':')[1]
                if not path.exists():
                    assert shutil.disk_usage(REPO).free - len(body) > 1024**3
                    path.write_bytes(body)
                return {'name': f['key'], 'source_url': f['links']['self'], 'bytes': len(body),
                        'official_md5': f['checksum'], 'official_md5_verified': True,
                        'sha256': sha(path), 'cache_path': path.relative_to(REPO).as_posix()}
            except Exception as e: errors.append({'attempt': attempt + 1, 'type': type(e).__name__, 'message': str(e)})
        return {'name': f['key'], 'HOLD': errors}
    with cf.ThreadPoolExecutor(max_workers=2) as pool: result = list(pool.map(fetch, files))
    manifest = {'source': 'EITPROCESSING_TEST_17423608', 'license': 'CC-BY-4.0',
                'selection_rule': 'All two available Sentec recording groups (fewer than three), each a/b split retained; device stratum only, not four recordings or subjects.',
                'files': [f for f in result if 'HOLD' not in f], 'holds': [f for f in result if 'HOLD' in f],
                'source_recording_groups': 2, 'independent_people': None, 'strict_training_nights_added': 0}
    dump(out / 'SENTEC_download_manifest.json', manifest)
    print(json.dumps({'files': len(manifest['files']), 'bytes': sum(f['bytes'] for f in manifest['files']), 'holds': manifest['holds']}), flush=True)


if __name__ == '__main__': main()

"""Fetch six immutable CC-BY VitalDB tracks from three preselected cases."""
import concurrent.futures as cf
import gzip
import json
import shutil
import threading
import urllib.request
from stage_two_tier_payloads import REPO, dump, sha

OUT = REPO/'dataset/catalog/two_tier/round028'
CACHE = REPO/'private_cache/two_tier_round028/VITALDB'
LOCK = threading.Lock()
MAX_BODY = 30 * 1024**2


def fetch(case, name, tid):
    path = CACHE/f'case{case:04d}_{name.replace("/", "_")}.csv.gz'
    url = 'https://api.vitaldb.net/' + tid
    errors = []
    if path.exists():
        body=path.read_bytes(); gzip.decompress(body)
        return {'caseid':case,'track':name,'tid':tid,'source_url':url,
                'cache_path':path.relative_to(REPO).as_posix(), 'bytes':len(body),
                'sha256':sha(path),'existing_verified_gzip_reused':True}
    for attempt in range(2):
        try:
            with LOCK:
                if shutil.disk_usage(REPO).free < 1024**3 + 4*MAX_BODY:
                    raise RuntimeError('Storage guard: reserve download and later LFS peak')
            req = urllib.request.Request(url,headers={'Accept-Encoding':'gzip','User-Agent':'SleepFM-dataset-audit/1.0'})
            with urllib.request.urlopen(req,timeout=35) as response:
                body=response.read(MAX_BODY+1)
                headers={k:response.headers.get(k) for k in ['Content-Type','Content-Encoding','ETag','Last-Modified']}
            if len(body)>MAX_BODY: raise RuntimeError('Pilot track exceeds bounded body size')
            if body[:2]!=b'\x1f\x8b': raise ValueError('Expected original gzip response')
            decoded=gzip.decompress(body)
            if not decoded.decode('utf-8-sig').startswith('Time,'): raise ValueError('Unexpected track header')
            with LOCK:
                if shutil.disk_usage(REPO).free-len(body)<1024**3: raise RuntimeError('Free-space guard')
                path.write_bytes(body)
            return {'caseid':case,'track':name,'tid':tid,'source_url':url,
                    'cache_path':path.relative_to(REPO).as_posix(),'bytes':len(body),
                    'sha256':sha(path),'headers':headers,'attempts':attempt+1,
                    'decoded_csv_bytes':len(decoded),'official_digest_available':False}
        except Exception as e:
            errors.append({'attempt':attempt+1,'type':type(e).__name__,'message':str(e)})
    return {'caseid':case,'track':name,'tid':tid,'source_url':url,'HOLD':errors}


def main():
    gate=json.loads((OUT/'VITALDB_SOURCE_GATE.json').read_text('utf8'))
    selected=gate['selected_cases'];assert [x['caseid'] for x in selected]==[1,3200,6388]
    jobs=[(c['caseid'],name,tid) for c in selected for name,tid in c['tracks'].items()]
    CACHE.mkdir(parents=True,exist_ok=True)
    with cf.ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda x:fetch(*x),jobs))
    manifest={'license':'CC-BY-4.0','license_source':'https://vitaldb.net/dataset/',
              'selection':gate['selection_rule'],'files':[r for r in results if 'HOLD' not in r],
              'holds':[r for r in results if 'HOLD' in r],
              'max_concurrent_downloads':2,'strict_training_nights_added':0}
    dump(OUT/'VITALDB_download_manifest.json',manifest)
    print(json.dumps({'files':len(manifest['files']),'holds':manifest['holds'],
                      'bytes':sum(r['bytes'] for r in manifest['files'])}),flush=True)


if __name__=='__main__':main()

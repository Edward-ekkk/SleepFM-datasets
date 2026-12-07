"""Fixed first/lower-middle/last pilot inside the bounded Dräger device stratum."""
import concurrent.futures as cf
import hashlib
import json
import shutil
import urllib.request
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round031';cache=REPO/'private_cache/two_tier_round031/EITPROCESSING';cache.mkdir(parents=True,exist_ok=True)
    primary=json.loads((out/'ZENODO_17423608_primary.json').read_text('utf8'));assert primary['metadata']['license']['id']=='cc-by-4.0'
    stratum=sorted([f for f in primary['files'] if f['key'].startswith('draeger_')],key=lambda f:f['key'])
    assert len(stratum)==6;selected=[stratum[0],stratum[(len(stratum)-1)//2],stratum[-1]]
    total=sum(f['size'] for f in selected)
    assert shutil.disk_usage(REPO).free>=1024**3+2*total+16*1024**2, 'Reserve pilot originals, LFS duplication and pending Infivision publication'
    def fetch(f):
        path=cache/f['key'];errors=[]
        for attempt in range(2):
            try:
                if path.exists():body=path.read_bytes()
                else:
                    with urllib.request.urlopen(f['links']['self'],timeout=35) as q:body=q.read(f['size']+1)
                assert len(body)==f['size'] and hashlib.md5(body).hexdigest()==f['checksum'].split(':')[1]
                if not path.exists():
                    assert shutil.disk_usage(REPO).free-len(body)>1024**3
                    path.write_bytes(body)
                return {'name':f['key'],'source_url':f['links']['self'],'bytes':len(body),
                        'official_md5':f['checksum'],'official_md5_verified':True,
                        'sha256':sha(path),'cache_path':path.relative_to(REPO).as_posix()}
            except Exception as e:errors.append({'attempt':attempt+1,'type':type(e).__name__,'message':str(e)})
        return {'name':f['key'],'HOLD':errors}
    with cf.ThreadPoolExecutor(max_workers=2) as pool:result=list(pool.map(fetch,selected))
    manifest={'source':'EITPROCESSING_TEST_17423608','license':'CC-BY-4.0',
        'selection_rule':'Fixed filename first/lower-middle/last among six Dräger exports. Device stratum only; not a completed whole12-file release pilot. Timpel oversized and Sentec split records not sampled here.',
        'files':[x for x in result if 'HOLD' not in x],'holds':[x for x in result if 'HOLD' in x],
        'source_independent_subject_count':None,'pressure_pod_signal_is_explicitly_unrelated_to_subject_breathing':True,
        'strict_training_nights_added':0}
    dump(out/'DRAEGER_EIT_pilot_manifest.json',manifest)
    print(json.dumps({'files':len(manifest['files']),'holds':manifest['holds'],
                      'bytes':sum(x['bytes'] for x in manifest['files'])}),flush=True)


if __name__=='__main__':main()

"""Complete the existing CC0 small cohort; reuse every verified pilot MAT."""
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import urllib.request
from stage_two_tier_payloads import REPO,dump,sha

OUT=REPO/'dataset/catalog/two_tier/round030'
CACHE=REPO/'private_cache/two_tier_round030/MMW_REFERENCE'
OLD=REPO/'private_cache/two_tier_round013/MMW_REFERENCE'


def fetch(item):
    f=item['dataFile'];directory=item['directoryLabel'];name=f['filename']
    assert directory.startswith('VS') and '/' not in directory and '\\' not in directory
    dst=CACHE/directory/name;dst.resolve().relative_to(CACHE.resolve());dst.parent.mkdir(parents=True,exist_ok=True)
    old=OLD/directory/name;url='https://dataverse.csuc.cat/api/access/datafile/'+str(f['id']);errors=[]
    for attempt in range(2):
        try:
            if dst.exists():body=dst.read_bytes();reused=old.exists()
            elif old.exists():
                body=old.read_bytes();assert hashlib.md5(body).hexdigest()==f['checksum']['value'];os.link(old,dst);reused=True
            else:
                if shutil.disk_usage(REPO).free < 1024**3+8*f['filesize']:raise RuntimeError('Storage guard')
                with urllib.request.urlopen(url,timeout=30) as q:body=q.read(f['filesize']+1)
                reused=False
            assert len(body)==f['filesize'] and hashlib.md5(body).hexdigest()==f['checksum']['value']
            if not dst.exists():dst.write_bytes(body)
            return {'filename':name,'source_directory':directory,'bytes':len(body),
                    'official_md5':f['checksum']['value'],'official_md5_verified':True,
                    'sha256':sha(dst),'cache_path':dst.relative_to(REPO).as_posix(),
                    'source_url':url,'reused_existing_pilot':reused}
        except Exception as e:errors.append({'attempt':attempt+1,'type':type(e).__name__,'message':str(e)})
    return {'filename':name,'source_directory':directory,'HOLD':errors}


def main():
    prior=json.loads((REPO/'dataset/catalog/two_tier/round013/MMW_REFERENCE_native_audit.json').read_text('utf8'))
    assert prior['paired_records']==6
    primary=json.loads((OUT/'MMW_REFERENCE_primary.json').read_text('utf8'))['data']['latestVersion']
    assert primary['license']['name']=='CC0 1.0'
    files=[f for f in primary['files'] if f['dataFile']['filename'].endswith('.mat')]
    assert len(files)==96 and all(not f.get('restricted',False) for f in files)
    required=sum(f['dataFile']['filesize'] for f in files if not (OLD/f['directoryLabel']/f['dataFile']['filename']).exists())
    assert shutil.disk_usage(REPO).free>=1024**3+3*required
    with cf.ThreadPoolExecutor(max_workers=2) as ex:result=list(ex.map(fetch,files))
    manifest={'source':'DC-99f0ff27f77f','license':'CC0-1.0','source_version':[1,3],
              'pilot_evidence':'round013/MMW_REFERENCE_native_audit.json',
              'files':[x for x in result if 'HOLD' not in x],'holds':[x for x in result if 'HOLD' in x],
              'source_cohort_people':24,'source_paired_conditions':48,
              'previous_pilot_people':3,'previous_paired_conditions':6,
              'new_people_if_complete':21,'new_paired_conditions_if_complete':42,
              'strict_training_nights_added':0}
    dump(OUT/'MMW_full_download_manifest.json',manifest)
    print(json.dumps({'files':len(manifest['files']),'reused_files':sum(x['reused_existing_pilot'] for x in manifest['files']),
                      'holds':manifest['holds'],'bytes':sum(x['bytes'] for x in manifest['files'])}),flush=True)


if __name__=='__main__':main()

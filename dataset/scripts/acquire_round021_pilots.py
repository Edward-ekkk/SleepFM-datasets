"""Fixed first/lower-middle/last pilots; at most two public transfers at once."""
import argparse, hashlib, json, shutil, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from stage_two_tier_payloads import REPO, dump, sha

OUT=REPO/'dataset/catalog/two_tier/round021'

def fetch(url,path,expected_sha=None,expected_md5=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        for attempt in range(2):
            try:
                with urllib.request.urlopen(url,timeout=45) as r: body=r.read()
                if expected_sha and hashlib.sha256(body).hexdigest()!=expected_sha:raise ValueError('Publisher SHA256 differs')
                if expected_md5 and hashlib.md5(body).hexdigest()!=expected_md5:raise ValueError('Publisher MD5 differs')
                path.write_bytes(body);break
            except Exception:
                if attempt:raise
    h=sha(path)
    if expected_sha:assert h==expected_sha
    if expected_md5:assert hashlib.md5(path.read_bytes()).hexdigest()==expected_md5
    return {'filename':path.name,'cache_path':path.relative_to(REPO).as_posix(),'bytes':path.stat().st_size,
            'sha256':h,'source_url':url,'publisher_sha256_verified':bool(expected_sha),'publisher_md5_verified':bool(expected_md5)}

def main():
    p=argparse.ArgumentParser();p.add_argument('source',choices=['HAPP','OSV']);p.add_argument('--all',action='store_true');args=p.parse_args()
    OUT.mkdir(exist_ok=True);base=REPO/'private_cache/two_tier_round021'/args.source
    # Reserve pending CASE LFS staging as well as this small pilot/bulk acquisition.
    assert shutil.disk_usage(REPO).free-630_000_000-30_000_000>=1_000_000_000
    if args.source=='HAPP':
        d=json.loads((OUT/'HAPP_figshare_primary.json').read_text('utf8'));files=sorted([f for f in d['files'] if f['name'].endswith('.csv')],key=lambda x:x['name'])
        fixed=[files[i] for i in [0,(len(files)-1)//2,len(files)-1]]
        if args.all:
            audit=json.loads((OUT/'HAPP_native_audit.json').read_text('utf8'));assert audit['records_audited']==3
        chosen=files if args.all else fixed
        def get(f):return fetch(f['download_url'],base/f['name'],expected_md5=f['computed_md5'])
        with ThreadPoolExecutor(2) as pool:rows=list(pool.map(get,chosen))
        dump(OUT/'HAPP_download_manifest.json',{'files':rows,'fixed_pilot':[f['name'] for f in fixed],
            'status':'COMPLETE_FULL20_RELEASE' if args.all else 'COMPLETE_FIXED3_PILOT','parent_deposit':d['doi'],
            'license_explicitly_established':False,'raw_rehosting_allowed':False})
    else:
        url='https://physionet.org/files/osv/1.0.0/'
        support=[fetch(url+n,base/n) for n in ['RECORDS','SHA256SUMS.txt','participants.csv']]
        sums={line.split()[1].removeprefix('./'):line.split()[0] for line in (base/'SHA256SUMS.txt').read_text().splitlines()}
        records=sorted((base/'RECORDS').read_text().split());fixed=[records[i] for i in [0,(len(records)-1)//2,len(records)-1]]
        if args.all:
            audit=json.loads((OUT/'OSV_native_audit.json').read_text('utf8'));assert audit['records_audited']==3
            assert audit['all_ASCII_within_one_LSB'] and all(r['independent_WFDB_digital_equal'] and r['independent_WFDB_physical_equal'] for r in audit['records'])
        chosen=records if args.all else fixed
        for f in support:
            if f['filename'] in sums:assert f['sha256']==sums[f['filename']];f['publisher_sha256_verified']=True
        names=[n+e for n in chosen for e in ['.hea','.dat','.txt']]
        def get(n):return fetch(url+n,base/n,expected_sha=sums[n])
        with ThreadPoolExecutor(2) as pool:rows=list(pool.map(get,names))
        rows+=support
        dump(OUT/'OSV_download_manifest.json',{'files':rows,'selected':chosen,'fixed_pilot':fixed,
            'status':'COMPLETE_FULL36_RELEASE' if args.all else 'COMPLETE_FIXED3_PILOT','license':'ODC-By-1.0'})
    print(json.dumps({'source':args.source,'files':len(rows),'bytes':sum(f['bytes'] for f in rows)}))

if __name__=='__main__':main()

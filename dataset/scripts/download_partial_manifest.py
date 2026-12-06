"""Restore a reviewed partial dataset from its original public sources by SHA256.

Usage: python dataset/scripts/download_partial_manifest.py --source BOAS
Only the bounded, published manifest is fetched. No training admission is granted.
"""
import argparse, hashlib, json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[2]

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,choices=['BOAS','BIDMC','SIM_APNOEA','CPAP_CIRCUM']);p.add_argument('--cache-root',type=Path,default=ROOT/'private_cache/two_tier_round001');args=p.parse_args()
    manifest=json.loads((ROOT/'dataset/catalog/two_tier/round001/DOWNLOAD_MANIFEST.json').read_text('utf8'))
    base=args.cache_root.resolve();base.mkdir(parents=True,exist_ok=True);files=[f for f in manifest['files'] if f['source']==args.source]
    for i,item in enumerate(files,1):
        u=urlsplit(item['url'])
        if u.scheme!='https' or u.hostname not in ['physionet.org','s3.amazonaws.com']:raise ValueError('Unapproved source host')
        dest=(base/item['path']).resolve();dest.relative_to(base);dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and dest.stat().st_size==item['bytes'] and sha(dest)==item['sha256']:continue
        tmp=dest.with_suffix(dest.suffix+'.part')
        with urlopen(Request(item['url'],headers={'User-Agent':'SleepFM-public-source-reconstruction/1.0'}),timeout=60) as response,tmp.open('wb') as f:
            for block in iter(lambda:response.read(1024*1024),b''):f.write(block)
        if tmp.stat().st_size!=item['bytes'] or sha(tmp)!=item['sha256']:raise ValueError('Source changed or download damaged; original cached file not overwritten')
        tmp.replace(dest);print(f'{i}/{len(files)} {item["path"]}',flush=True)
    print(json.dumps({'status':'FILES_RECONSTRUCTED','source':args.source,'files':len(files),'training_admission':False}))

if __name__=='__main__':main()

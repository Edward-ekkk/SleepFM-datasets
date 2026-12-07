"""Retrieve only the processed respiratory file and its provenance, not unrelated eye data."""
import hashlib,json,urllib.request
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round009';tree=json.loads((out/'RESP_PERCEPT_github_tree.json').read_text('utf8'));ref='c43468bed11724e97940ed0fbc83f53c9f2a9506';root=REPO/'private_cache/two_tier_round009/BISTABLE_RESP';root.mkdir(parents=True,exist_ok=True);files=[]
    for name in ['LICENSE','README.md','Analysis_script.m','Resp_data.mat']:
        f=next(f for f in tree['tree'] if f['path']==name);p=root/name;url=f'https://raw.githubusercontent.com/lisa-st19/dataset-bistable-resp/{ref}/{name}'
        if not p.exists():
            temp=p.with_suffix(p.suffix+'.part')
            with urllib.request.urlopen(url,timeout=60) as response,temp.open('wb') as dest:
                while True:
                    b=response.read(1024*1024)
                    if not b:break
                    dest.write(b)
            assert temp.stat().st_size==f['size'];b=temp.read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['sha'];temp.replace(p)
        b=p.read_bytes();assert len(b)==f['size'] and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['sha']
        if name=='LICENSE':assert b'MIT License' in b
        files.append({'filename':name,'bytes':len(b),'sha256':sha(p),'source_git_blob_sha1':f['sha'],'git_blob_verified':True,'url':url,'cache_path':p.relative_to(REPO).as_posix()})
        dump(out/'RESP_PERCEPT_download_manifest.json',{'ref':ref,'files':files,'not_original_raw_recordings':True});print('Verified '+name,flush=True)


if __name__=='__main__':main()

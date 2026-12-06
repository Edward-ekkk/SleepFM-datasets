"""Place verified public originals inside their dataset's two-tier folder.

Files are hard-linked when on the same volume, otherwise copied, then hashed.
Git LFS stores bytes; a manifest-only directory is not reported as published data.
"""
import argparse, hashlib, json, os, shutil
from pathlib import Path

REPO=Path(__file__).resolve().parents[2]
FOLDERS={'BIDMC':'DC-6ec1703b13bd','BOAS':'BOAS','SIM_APNOEA':'SIM_APNOEA','CPAP_CIRCUM':'CPAP_CIRCUMFERENCE30'}

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024**2),b''):h.update(b)
    return h.hexdigest()

def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')

def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,default=REPO/'dataset/catalog/two_tier/round001/DOWNLOAD_MANIFEST.json');p.add_argument('--cache',type=Path,default=REPO/'private_cache/two_tier_round001');a=p.parse_args()
    manifests=json.loads(a.manifest.read_text('utf8'))['files'];source_root=a.cache.resolve();dataset_root=(REPO/'dataset/partially_compatible').resolve()
    grouped={}
    for item in manifests:
        source=item['source'];folder=FOLDERS[source];relative=Path(item['path']);assert relative.parts[0]==source
        src=(source_root/relative).resolve();src.relative_to(source_root)
        dest=(dataset_root/folder/'data'/Path(*relative.parts[1:])).resolve();dest.relative_to(dataset_root)
        assert src.is_file() and src.stat().st_size==item['bytes'] and sha(src)==item['sha256'],src
        if not dest.exists():
            dest.parent.mkdir(parents=True,exist_ok=True)
            try:os.link(src,dest)
            except OSError:shutil.copyfile(src,dest)
        assert dest.stat().st_size==item['bytes'] and sha(dest)==item['sha256'],dest
        grouped.setdefault(folder,[]).append({'path':dest.relative_to(REPO).as_posix(),'bytes':item['bytes'],'sha256':item['sha256'],'source_url':item['url'],'storage':'git_lfs','local_body_verified':True})
    for folder,files in grouped.items():
        base=dataset_root/folder;path=base/'PAYLOADS.json'
        old=json.loads(path.read_text('utf8'))['files'] if path.exists() else []
        bypath={x['path']:x for x in old}
        for x in files:
            if x['path'] in bypath:assert x['sha256']==bypath[x['path']]['sha256']
            bypath[x['path']]=x
        values=sorted(bypath.values(),key=lambda x:x['path'])
        dump(path,{'source':folder,'files':values,'files_count':len(values),'bytes':sum(x['bytes'] for x in values),'remote_body_verification':'See publication receipt; local staging alone does not certify GitHub bytes.'})
        (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii',newline='\n')
    print(json.dumps({'files_staged':sum(len(x) for x in grouped.values()),'sources':list(grouped),'publication':'PENDING_LFS_PUSH_AND_REMOTE_DOWNLOAD_CHECK'},ensure_ascii=False))

if __name__=='__main__':main()

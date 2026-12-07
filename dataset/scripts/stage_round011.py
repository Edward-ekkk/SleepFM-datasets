"""Publish byte-identical verified originals with per-source manifests and licenses."""
import json, os
from pathlib import Path
from stage_two_tier_payloads import REPO, dump, sha


def main():
    out=REPO/'dataset/catalog/two_tier/round011'
    for source,manifests in [('RREST_MIMIC_SQI',['RREST_small_files_manifest.json','RREST_waveform_manifest.json']),('VITASTRESS',['VITASTRESS_download_manifest.json'])]:
        base=REPO/'dataset/partially_compatible'/source;files=[]
        for name in manifests:
            m=json.loads((out/name).read_text('utf8'))
            for item in m['files']:
                src=REPO/item['cache_path']
                assert src.stat().st_size==item['bytes'] and sha(src)==item['sha256']
                relative=Path(item['source_path']).relative_to('data') if source=='VITASTRESS' else Path(item['filename'])
                dst=(base/'data'/relative).resolve();dst.relative_to((base/'data').resolve());dst.parent.mkdir(parents=True,exist_ok=True)
                if not dst.exists():os.link(src,dst)
                assert sha(dst)==item['sha256']
                files.append({'path':dst.relative_to(REPO).as_posix(),'bytes':item['bytes'],'sha256':item['sha256'],'source_url':item['url'],'storage':'git_lfs','local_body_verified':True})
        if source=='VITASTRESS':
            dst=base/'data/AUTHOR_README.md';src=out/'VITASTRESS_author_README.md'
            if not dst.exists():os.link(src,dst)
            assert sha(src)==sha(dst)
            files.append({'path':dst.relative_to(REPO).as_posix(),'bytes':dst.stat().st_size,'sha256':sha(dst),'source_url':'https://github.com/paulvincenz/VitaStress/blob/d3d308cffe4bfe95a17a406cfdf90ac54e6cab5b/README.md','storage':'git_lfs','local_body_verified':True,'role':'Author license and citation notice; text fetched by GitHub connector'})
        dump(base/'PAYLOADS.json',{'source':source,'files':files,'files_count':len(files),'bytes':sum(x['bytes'] for x in files),'remote_body_verification':'Local staging only; see public download receipt after push.'})
        (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii',newline='\n')
        print(source,len(files))


if __name__=='__main__':main()

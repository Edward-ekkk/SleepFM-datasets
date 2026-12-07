"""Restore one old record, then download only missing fixed-pilot PEEP files."""
import concurrent.futures,hashlib,json,os,shutil,urllib.request
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round025';cache=REPO/'private_cache/two_tier_round025/PEEP'
    plan=json.loads((out/'PEEP_fixed_pilot.json').read_text('utf8'));files=plan['files']
    assert all('HOLD' not in f for f in files)
    restore=json.loads((out/'PEEP_EXISTING_RECORD_RESTORATION.json').read_text('utf8'))
    existing={'Processed_Dataset/ProcessedData_Subject01.csv':REPO/restore['cache_path'],
              'README.txt':out/'PEEP_README.txt','LICENSE.txt':out/'PEEP_LICENSE.txt'}
    for name,src in existing.items():
        f=next(x for x in files if x['path']==name);assert sha(src)==f['sha256']
        dest=cache/name;dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():os.link(src,dest)
        assert sha(dest)==f['sha256']
    pending=sum(f['bytes'] for f in files if not (cache/f['path']).exists())
    assert shutil.disk_usage(cache).free-2*pending-restore['bytes']>=1_000_000_000
    def get(f):
        p=(cache/f['path']).resolve();p.relative_to(cache.resolve());network=False
        try:
            if p.exists():assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
            else:
                p.parent.mkdir(parents=True,exist_ok=True);part=p.with_suffix(p.suffix+'.part')
                for attempt in range(2):
                    try:
                        h=hashlib.sha256();n=0
                        with urllib.request.urlopen(f['source_url'],timeout=35) as r,part.open('wb') as stream:
                            while b:=r.read(1024**2):
                                if shutil.disk_usage(cache).free-len(b)<1_000_000_000:raise RuntimeError('Storage reserve')
                                stream.write(b);h.update(b);n+=len(b)
                                if n>f['bytes']:raise ValueError('Size overflow')
                        assert n==f['bytes'] and h.hexdigest()==f['sha256'];os.replace(part,p);network=True;break
                    except Exception:
                        if attempt==1:raise
            print('VERIFIED',f['path'],flush=True)
            return {**f,'cache_path':p.relative_to(REPO).as_posix(),'official_sha256_verified':True,
                    'new_network_download':network,'old_record_restored':f['path']==plan['existing_record_reused']}
        except Exception as exc:
            print('HOLD',f['path'],str(exc),flush=True);return {'path':f['path'],'HOLD':str(exc),'retry_limit':1}
    report={'source':plan['source'],'selected_trials':plan['selected_trials'],'files':[],'errors':[],
            'maximum_concurrent_downloads':2,'minimum_free_bytes':1_000_000_000}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        for r in executor.map(get,files):
            report['errors' if 'HOLD' in r else 'files'].append(r);dump(out/'PEEP_download_manifest.json',report)
    report['status']='COMPLETE_FIXED3_PILOT' if not report['errors'] else 'PARTIAL_PILOT_HOLD'
    dump(out/'PEEP_download_manifest.json',report)


if __name__=='__main__':main()

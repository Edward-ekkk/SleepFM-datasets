"""Acquire fixed raw text/E4 pilot members without loading serialized Python objects."""
import hashlib, json, os, shutil, time, zipfile
from acquire_stillness_respiration import RetryRange
from stage_two_tier_payloads import REPO, dump, sha


def main():
    out=REPO/'dataset/catalog/two_tier/round019';cache=REPO/'private_cache/two_tier_round019/WESAD'
    inv=json.loads((out/'WESAD_inventory.json').read_text('utf8'))
    ids=sorted({f['name'].split('/')[1] for f in inv['members'] if f['name'].endswith('_respiban.txt')},key=lambda s:int(s[1:]))
    pilot=[ids[0],ids[(len(ids)-1)//2],ids[-1]];assert pilot==['S2','S9','S17']
    selected=[f for s in pilot for f in inv['members'] if f['name'] in [f'WESAD/{s}/{s}_respiban.txt',f'WESAD/{s}/{s}_E4_Data.zip']]
    required=sum(f['bytes'] for f in selected if not (cache/f['name']).exists())
    assert shutil.disk_usage(cache).free-required>1_000_000_000, 'Keep 1GB reserve; originals are local-only and need no LFS copy'
    remote=RetryRange(inv['resolved_download_url'],inv['parent_bytes'])
    report={'fixed_pilot':pilot,'files':[],'errors':[],'parent_zip_full_hash_verified':False,
            'raw_original_redistribution_permission_established':False,'status':'ACQUIRING'}
    with zipfile.ZipFile(remote) as z:
        for item in selected:
            name=item['name'];p=cache/name;p.parent.mkdir(parents=True,exist_ok=True);start=time.monotonic();last=start
            try:
                if p.exists():
                    raise RuntimeError('Existing original requires manifest reuse; never overwrite it')
                tmp=p.with_suffix(p.suffix+'.part');received=0;digest=hashlib.sha256()
                with z.open(name) as member,tmp.open('wb') as target:
                    while b:=member.read(8*1024**2):
                        if shutil.disk_usage(cache).free-len(b)<1_000_000_000:raise RuntimeError('1GB free-space guard')
                        target.write(b);digest.update(b);received+=len(b)
                        if time.monotonic()-last>25:
                            print(json.dumps({'member':name,'received':received,'expected':item['bytes']}),flush=True);last=time.monotonic()
                assert received==item['bytes'];os.replace(tmp,p)
                assert sha(p)==digest.hexdigest()
                report['files'].append({'member':name,'bytes':received,'sha256':digest.hexdigest(),
                  'member_crc32':item['crc32'],'complete_member_crc_verified':True,
                  'cache_path':p.relative_to(REPO).as_posix(),'source_url':inv['resolved_download_url']})
                dump(out/'WESAD_download_manifest.json',report);print('COMPLETE',name,received,flush=True)
            except Exception as exc:
                report['errors'].append({'member':name,'error':str(exc),'same_range_retry_limit':1})
                dump(out/'WESAD_download_manifest.json',report);print('HOLD',name,str(exc),flush=True)
    assert remote.etags=={inv['etag']}
    report.update(status='COMPLETE_FIXED_PILOT' if len(report['files'])==6 else 'PARTIAL_PILOT_WITH_HOLDS',
                  etag_stable_all_ranges=True,range_receipts=remote.receipts)
    dump(out/'WESAD_download_manifest.json',report)


if __name__=='__main__':main()

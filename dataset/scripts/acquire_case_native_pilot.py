"""Fixed raw physiological/joystick records from the CASE full archive."""
import hashlib,json,os,shutil,time,urllib.request,zipfile
from acquire_stillness_respiration import RetryRange
from stage_two_tier_payloads import REPO,dump


def main():
    out=REPO/'dataset/catalog/two_tier/round020';cache=REPO/'private_cache/two_tier_round020/CASE';cache.mkdir(exist_ok=True)
    inv=json.loads((out/'CASE_archive_inventory.json').read_text('utf8'));f=inv['source_file']
    pilot=[1,15,30]
    names=[f'CASE_full/data/raw/{folder}/sub{s}_{suffix}.txt' for s in pilot for folder,suffix in [('physiological','DAQ'),('annotations','joystick')]]
    selected=[next(m for m in inv['members'] if m['name']==name) for name in names]
    required=sum(m['bytes'] for m in selected if not (cache/m['name']).exists())
    assert shutil.disk_usage(cache).free-2*required>1_000_000_000,'Include all originals plus LFS cache before retrieval'
    def identity():
        with urllib.request.urlopen('https://api.figshare.com/v2/articles/8869157',timeout=30) as response:now=json.load(response)
        current=next(x for x in now['files'] if x['id']==f['id'])
        assert all(current[k]==f[k] for k in ['id','size','computed_md5','download_url'])
        return {'file_id':f['id'],'official_size_and_md5_unchanged':True}
    report={'fixed_pilot':pilot,'before':identity(),'files':[],'errors':[],'parent_full_md5_verified':False,'status':'ACQUIRING'}
    remote=RetryRange(f['download_url'],f['size'])
    with zipfile.ZipFile(remote) as z:
        for item in selected:
            p=cache/item['name'];p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),'Do not overwrite an original'
            try:
                part=p.with_suffix('.txt.part');h=hashlib.sha256();received=0;last=time.monotonic()
                with z.open(item['name']) as member,part.open('wb') as target:
                    while b:=member.read(8*1024**2):
                        if shutil.disk_usage(cache).free-len(b)<1_000_000_000:raise RuntimeError('1GB storage reserve reached')
                        target.write(b);h.update(b);received+=len(b)
                        if time.monotonic()-last>25:
                            print(json.dumps({'member':item['name'],'received':received,'expected':item['bytes']}),flush=True);last=time.monotonic()
                assert received==item['bytes'];os.replace(part,p)
                report['files'].append({'member':item['name'],'bytes':received,'sha256':h.hexdigest(),'member_crc32':item['crc32'],
                  'complete_member_crc_verified':True,'cache_path':p.relative_to(REPO).as_posix(),'source_url':f['download_url']})
                dump(out/'CASE_download_manifest.json',report);print('COMPLETE',item['name'],received,flush=True)
            except Exception as exc:
                report['errors'].append({'member':item['name'],'error':str(exc),'same_range_retry_limit':1})
                dump(out/'CASE_download_manifest.json',report);print('HOLD',item['name'],str(exc),flush=True)
    report['after']=identity();report['range_receipts']=remote.receipts
    report['status']='COMPLETE_FIXED_THREE_PEOPLE_NATIVE_PILOT' if len(report['files'])==6 else 'PARTIAL_ACQUISITION_HOLD'
    dump(out/'CASE_download_manifest.json',report)


if __name__=='__main__':main()

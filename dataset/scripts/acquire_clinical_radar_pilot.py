"""Fixed complete MAT members from all three published clinical-radar archives."""
import hashlib,json,os,shutil,urllib.request,zipfile
from acquire_stillness_respiration import RetryRange
from stage_two_tier_payloads import REPO,dump,sha

def main():
    out=REPO/'dataset/catalog/two_tier/round023';inv=json.loads((out/'CLINICAL_RADAR_archive_inventory.json').read_text('utf8'))
    selected=json.loads((out/'CLINICAL_RADAR_fixed_selection.json').read_text('utf8'))['selected']
    cache=REPO/'private_cache/two_tier_round023/CLINICAL_RADAR';cache.mkdir(parents=True,exist_ok=True)
    assert shutil.disk_usage(cache).free-sum(x['bytes'] for x in selected)>=1_000_000_000
    report={'files':[],'errors':[],'status':'ACQUIRING_FIXED3','parent_full_MD5_verified':False,'raw_rehosting_allowed':False}
    for item in selected:
        ar=next(a for a in inv['archives'] if a['source_file']['id']==item['source_file_id']);f=ar['source_file'];p=(cache/item['name']).resolve();p.relative_to(cache.resolve())
        try:
            remote=RetryRange(f['download_url'],f['size'])
            with zipfile.ZipFile(remote) as z:
                zi=z.getinfo(item['name']);assert zi.file_size==item['bytes'] and zi.CRC==item['crc32']
                if not p.exists():
                    p.parent.mkdir(parents=True,exist_ok=True);part=p.with_suffix('.mat.part');h=hashlib.sha256();n=0
                    with z.open(item['name']) as member,part.open('wb') as target:
                        while b:=member.read(4*1024**2):
                            if shutil.disk_usage(cache).free-len(b)<1_000_000_000:raise RuntimeError('1GB reserve reached')
                            target.write(b);h.update(b);n+=len(b)
                    assert n==zi.file_size;os.replace(part,p)
                else:
                    import zlib
                    assert p.stat().st_size==zi.file_size and zlib.crc32(p.read_bytes())==zi.CRC
            report['files'].append({'member':item['name'],'source_file_id':f['id'],'bytes':p.stat().st_size,'sha256':sha(p),
                'member_crc32':zi.CRC,'complete_member_crc_verified':True,'cache_path':p.relative_to(REPO).as_posix(),
                'source_url':f['download_url'],'range_receipts':remote.receipts})
            print('COMPLETE',item['name'],p.stat().st_size,flush=True)
        except Exception as exc:
            report['errors'].append({'member':item['name'],'exception':type(exc).__name__,'message':str(exc),'range_retry_limit':1})
            print('HOLD',item['name'],str(exc),flush=True)
        dump(out/'CLINICAL_RADAR_download_manifest.json',report)
    report['status']='COMPLETE_FIXED3_NATIVE_MAT' if len(report['files'])==3 else 'PARTIAL_FIXED_PILOT_HOLD'
    dump(out/'CLINICAL_RADAR_download_manifest.json',report)

if __name__=='__main__':main()

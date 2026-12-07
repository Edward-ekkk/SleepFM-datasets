"""Expand after fixed native pilot; retain complete official ZIP in research cache only."""
import hashlib,json,os,shutil,time,urllib.request
from stage_two_tier_payloads import REPO,dump

def main():
    out=REPO/'dataset/catalog/two_tier/round022';a=json.loads((out/'GUARDIAN_native_audit.json').read_text('utf8'))
    assert a['native_records_acquired']==3 and a['all_six_native_arrays_independently_decoded']
    dump(out/'GUARDIAN_fixed_pilot_audit.json',a)
    f=json.loads((out/'GUARDIAN_9691544_primary.json').read_text('utf8'))['files'][0]
    p=REPO/'private_cache/two_tier_round022/GUARDIAN'/f['name'];assert not p.exists()
    assert shutil.disk_usage(REPO).free-f['size']>=1_000_000_000
    report={'source_file':f,'files':[],'raw_rehosting_allowed':False,'status':'ACQUIRING_COMPLETE_RELEASE_AFTER_FIXED3_PILOT','attempts':[]}
    part=p.with_suffix('.zip.part')
    for attempt in range(2):
        try:
            h=hashlib.sha256();md5=hashlib.md5();size=0;last=time.monotonic()
            with urllib.request.urlopen(f['download_url'],timeout=60) as r,part.open('wb') as target:
                while b:=r.read(4*1024**2):
                    if shutil.disk_usage(REPO).free-len(b)<1_000_000_000:raise RuntimeError('1GB reserve reached')
                    target.write(b);h.update(b);md5.update(b);size+=len(b)
                    if time.monotonic()-last>25:print('GUARDIAN_BYTES',size,'/',f['size'],flush=True);last=time.monotonic()
            assert size==f['size'] and md5.hexdigest()==f['computed_md5']
            os.replace(part,p)
            report['files']=[{'filename':p.name,'cache_path':p.relative_to(REPO).as_posix(),'source_url':f['download_url'],
                 'bytes':size,'sha256':h.hexdigest(),'md5':md5.hexdigest(),'publisher_MD5_verified':True}]
            report['status']='COMPLETE_OFFICIAL_FULL_ARCHIVE_MD5_VERIFIED';dump(out/'GUARDIAN_full_download_manifest.json',report)
            print('COMPLETE_GUARDIAN_FULL_ARCHIVE',size,flush=True);return
        except Exception as exc:
            report['attempts'].append({'attempt':attempt+1,'exception':type(exc).__name__,'message':str(exc)})
            report['status']='RETRYING_ONCE' if attempt==0 else 'HOLD_AFTER_ONE_RETRY';dump(out/'GUARDIAN_full_download_manifest.json',report)
            if attempt:raise
            print('GUARDIAN_RETRY_ONCE',type(exc).__name__,flush=True)

if __name__=='__main__':main()

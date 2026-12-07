"""Retrieve three complete original HDF members by range, retaining ZIP CRC evidence."""
import json,os,shutil,time,urllib.request,zipfile
from stage_two_tier_payloads import REPO,dump,sha
from inspect_sonata_archive import VersionedRange


def main():
    out=REPO/'dataset/catalog/two_tier/round016';cache=REPO/'private_cache/two_tier_round016/HANDCYCLING';cache.mkdir(parents=True,exist_ok=True)
    meta=json.loads((out/'HANDCYCLING_primary.json').read_text('utf8'))
    selection=json.loads((out/'HANDCYCLING_pilot_inventory.json').read_text('utf8'))['selected']
    selected=[(next(f for f in meta['files'] if f['key']==s['file']),next(m for m in s['members'] if m['name'].endswith('.h5'))) for s in selection]
    new=sum(m['bytes'] for f,m in selected if not (cache/m['name']).exists())
    assert shutil.disk_usage(cache).free-2*new-125_000_000>=1_000_000_000,'Include complete HDFs, LFS copies, DriveDB LFS peak and 1GB reserve'
    def identity():
        with urllib.request.urlopen('https://zenodo.org/api/records/23168228',timeout=40) as r:now=json.load(r)
        for expected,m in selected:
            actual=next(f for f in now['files'] if f['key']==expected['key'])
            assert all(actual[k]==expected[k] for k in ['id','key','size','checksum'])
        return {'record_id':now['id'],'fixed_file_metadata_unchanged':True}
    report={'before':identity(),'files':[],'errors':[],'full_parent_zip_md5_verified':False,
            'selection':'chronological first/middle/last, fixed before waveform inspection','participants':1}
    for f,m in selected:
        p=(cache/m['name']).resolve();p.relative_to(cache.resolve());p.parent.mkdir(parents=True,exist_ok=True)
        remote=VersionedRange(f['links']['self'],f['size']);started=time.monotonic()
        for attempt in range(2):
            try:
                crc=0;received=0
                import zlib
                with zipfile.ZipFile(remote) as z:
                    info=z.getinfo(m['name']);assert info.file_size==m['bytes'] and info.CRC==m['crc32']
                    if p.exists():
                        with p.open('rb') as handle:
                            while b:=handle.read(16*1024**2):received+=len(b);crc=zlib.crc32(b,crc)
                    else:
                        part=p.with_suffix('.h5.part');last=0
                        with z.open(info) as member,part.open('wb') as handle:
                            while b:=member.read(16*1024**2):
                                handle.write(b);received+=len(b);crc=zlib.crc32(b,crc)
                                if time.monotonic()-last>=25:
                                    progress={'status':'DOWNLOADING','member':m['name'],'bytes_received':received,'expected_bytes':m['bytes']}
                                    dump(out/'HANDCYCLING_download_progress.json',progress);print(json.dumps(progress),flush=True);last=time.monotonic()
                        assert received==m['bytes'] and crc==m['crc32'];os.replace(part,p)
                assert received==m['bytes'] and crc==m['crc32']
                row={'member':m['name'],'bytes':received,'sha256':sha(p),'member_crc32':crc,'complete_member_crc_verified':True,
                     'source_url':f['links']['self'],'parent_zip':f['key'],'parent_publisher_checksum':f['checksum'],
                     'parent_full_checksum_verified':False,'cache_path':p.relative_to(REPO).as_posix(),'range_receipts':remote.receipts}
                report['files'].append(row);dump(out/'HANDCYCLING_download_manifest.json',report);print('COMPLETE '+m['name'],flush=True);break
            except Exception as e:
                report['errors'].append({'member':m['name'],'attempt':attempt+1,'error':str(e)})
                dump(out/'HANDCYCLING_download_manifest.json',report)
                if attempt==1:print('HOLD '+m['name']+' '+str(e),flush=True)
        print('Elapsed seconds',round(time.monotonic()-started,1),flush=True)
    report['after']=identity();report['status']='COMPLETE_THREE_NATIVE_HDF_MEMBERS' if len(report['files'])==3 else 'PARTIAL_HOLD_RECORDED'
    dump(out/'HANDCYCLING_download_manifest.json',report);dump(out/'HANDCYCLING_download_progress.json',{'status':report['status'],'complete_members':len(report['files'])})


if __name__=='__main__':main()

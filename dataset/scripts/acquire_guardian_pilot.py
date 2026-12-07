"""Restore an excluded thermal-flow source using fixed complete ZIP members."""
import hashlib,json,re,shutil,urllib.request,zipfile
from pathlib import PurePosixPath
from acquire_stillness_respiration import RetryRange
from stage_two_tier_payloads import REPO,dump,sha

def main():
    out=REPO/'dataset/catalog/two_tier/round022';inv=json.loads((out/'GUARDIAN_archive_inventory.json').read_text('utf8'));f=inv['source_file']
    mat=sorted([m for m in inv['members'] if m['name'].endswith('.mat')],key=lambda x:(int(re.search(r'measurement_data_person(\d+)',x['name']).group(1)),PurePosixPath(x['name']).name))
    selected=[mat[i] for i in [0,(len(mat)-1)//2,len(mat)-1]];names=[]
    for m in selected:
        p=PurePosixPath(m['name']);stamp=re.search(r'DATASET_(.*?)_Person',p.name).group(1)
        names.extend([m['name'],str(p.parent/('Peak_'+stamp+'.csv'))])
    names.append('overview_and_rating.xlsx')
    assert all(any(m['name']==name for m in inv['members']) for name in names)
    dump(out/'GUARDIAN_fixed_selection.json',{'method':'All MAT records ordered by numeric participant then original timestamp filename; first/lower-middle/last fixed before waveform review',
         'released_MAT_records':len(mat),'released_people':11,'selected':selected,'paired_peaks_are_ECG_not_respiration_labels':True})
    cache=REPO/'private_cache/two_tier_round022/GUARDIAN';cache.mkdir(parents=True,exist_ok=True)
    required=sum(m['bytes'] for m in inv['members'] if m['name'] in names)
    assert shutil.disk_usage(cache).free-required>=1_000_000_000
    def identity():
        with urllib.request.urlopen('https://api.figshare.com/v2/articles/9691544',timeout=35) as r:d=json.load(r)
        actual=next(x for x in d['files'] if x['id']==f['id'])
        assert all(actual[k]==f[k] for k in ['size','computed_md5','download_url'])
        return {'source_file_id':f['id'],'size_and_publisher_md5_metadata_unchanged':True}
    report={'before':identity(),'files':[],'parent_full_md5_verified':False,'raw_rehosting_allowed':False,'status':'ACQUIRING_FIXED3'}
    remote=RetryRange(f['download_url'],f['size'])
    with zipfile.ZipFile(remote) as z:
        for name in names:
            p=(cache/name).resolve();p.relative_to(cache.resolve());info=z.getinfo(name)
            if not p.exists():
                data=z.read(name);assert len(data)==info.file_size;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            else:
                import zlib
                assert p.stat().st_size==info.file_size and zlib.crc32(p.read_bytes())==info.CRC
            row={'member':name,'bytes':p.stat().st_size,'sha256':sha(p),'member_crc32':info.CRC,'complete_member_crc_verified':True,
                 'cache_path':p.relative_to(REPO).as_posix(),'source_url':f['download_url']}
            report['files'].append(row);dump(out/'GUARDIAN_download_manifest.json',report);print('COMPLETE',p.name,flush=True)
    report['after']=identity();report['range_receipts']=remote.receipts;report['status']='COMPLETE_FIXED_THREE_RECORDS_WITH_PAIRED_ECG_AND_QUALITY_TABLE'
    dump(out/'GUARDIAN_download_manifest.json',report)

if __name__=='__main__':main()

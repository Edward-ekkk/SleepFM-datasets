"""Fetch fixed native BH3/E4 pilot members without full or processed duplicate ZIPs."""
import json, urllib.request, zipfile, zlib
from stage_two_tier_payloads import REPO, dump, sha
from inspect_sonata_archive import VersionedRange


def main():
    out=REPO/'dataset/catalog/two_tier/round012'
    meta=json.loads((out/'EMOWEAR_primary.json').read_text('utf8'))
    inventory=json.loads((out/'EMOWEAR_raw_inventory.json').read_text('utf8'))
    f=next(x for x in meta['files'] if x['key']=='raw.zip')
    candidates=sorted(x['name'] for x in inventory['members'] if x['name'].endswith('/bh3.zip'))
    selected=[candidates[i] for i in [0,len(candidates)//2,len(candidates)-1]]
    prefixes=[x.rsplit('/',1)[0]+'/' for x in selected]
    members=[x for x in inventory['members'] if any(x['name'].startswith(p) for p in prefixes) and x['name'].rsplit('/',1)[-1] in ['bh3.zip','e4.zip']]
    dump(out/'EMOWEAR_pilot_selection.json',{'method':'sorted native BH3 participants first/middle/last before signals','source_BH3_recordings':len(candidates),'selected':selected,'paired_members':members})
    def identity():
        with urllib.request.urlopen('https://zenodo.org/api/records/10407279',timeout=45) as r:d=json.load(r)
        actual=next(x for x in d['files'] if x['key']=='raw.zip')
        assert all(actual[k]==f[k] for k in ['id','key','size','checksum'])
        return {'record_id':10407279,'file_id':actual['id'],'checksum':actual['checksum'],'size':actual['size']}
    remote=VersionedRange(f['links']['self'],f['size'])
    report={'files':[],'before':identity(),'full_archive_md5_verified':False,'errors':[],'source_url':f['links']['self']}
    try:
        with zipfile.ZipFile(remote) as z:
            for item in members:
                i=z.getinfo(item['name']);assert i.file_size==item['bytes'] and i.CRC==item['crc32']
                p=(REPO/'private_cache/two_tier_round012/EMOWEAR'/i.filename).resolve();p.relative_to((REPO/'private_cache/two_tier_round012/EMOWEAR').resolve());p.parent.mkdir(parents=True,exist_ok=True)
                b=p.read_bytes() if p.exists() else z.read(i)
                assert len(b)==i.file_size and zlib.crc32(b)==i.CRC
                if not p.exists():p.write_bytes(b)
                report['files'].append({'member':i.filename,'bytes':len(b),'sha256':sha(p),'member_crc32':i.CRC,'complete_member_crc_verified':True,'cache_path':p.relative_to(REPO).as_posix()})
                dump(out/'EMOWEAR_download_manifest.json',report);print('Verified '+i.filename,flush=True)
        report['after']=identity();report['status']='SELECTED_COMPLETE_MEMBERS_VERIFIED_METADATA_STABLE'
    except Exception as e:report['errors'].append(str(e));report['status']='HOLD'
    report['range_receipts']=remote.receipts;dump(out/'EMOWEAR_download_manifest.json',report)
    print(json.dumps({'status':report['status'],'files':len(report['files']),'errors':report['errors']}),flush=True)


if __name__=='__main__':main()

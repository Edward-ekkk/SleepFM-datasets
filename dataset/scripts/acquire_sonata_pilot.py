"""Retrieve three fixed participant/song exports and paired device modalities."""
import json,zipfile
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha
from inspect_sonata_archive import VersionedRange,check_metadata


def main():
    out=REPO/'dataset/catalog/two_tier/round010';meta=json.loads((out/'SONATA_primary.json').read_text('utf8'));inventory=json.loads((out/'SONATA_versioned_inventory.json').read_text('utf8'));f=meta['files'][0]
    candidates=sorted([x for x in inventory['members'] if '/RESP_medicom_' in x['name']],key=lambda x:(int(x['name'].split('/')[1]),int(x['name'].split('/')[2].removeprefix('Song'))))
    selected=[candidates[i] for i in [0,len(candidates)//2,len(candidates)-1]];prefixes=['/'.join(x['name'].split('/')[:3])+'/' for x in selected]
    members=[x for x in inventory['members'] if x['bytes'] and (any(x['name'].startswith(p) for p in prefixes) or x['name'].endswith('SONATA_participants.xlsx'))]
    assert sum(x['bytes'] for x in members)<100*1024**2
    dump(out/'SONATA_pilot_selection.json',{'method':'numeric person then song sorted; fixed first, middle and last respiratory member; all paired source modalities','selected_respiration':[x['name'] for x in selected],'available_respiration_members':len(candidates),'paired_member_count':len(members)})
    remote=VersionedRange(f['links']['self'],f['size']);report={'files':[],'before':check_metadata(meta),'http_ETag_not_available':True,'full_archive_md5_verified':False,'errors':[],'source_file_checksum':f['checksum'],'source_url':f['links']['self']}
    try:
        with zipfile.ZipFile(remote) as z:
            for item in members:
                name=item['name'];i=z.getinfo(name);assert i.file_size==item['bytes'] and i.CRC==item['crc32']
                p=(REPO/'private_cache/two_tier_round010/SONATA'/name).resolve();p.relative_to((REPO/'private_cache/two_tier_round010/SONATA').resolve());p.parent.mkdir(parents=True,exist_ok=True)
                if not p.exists():
                    b=z.read(i);assert len(b)==i.file_size;p.write_bytes(b)
                else:
                    import zlib
                    b=p.read_bytes();assert len(b)==i.file_size and zlib.crc32(b)==i.CRC
                report['files'].append({'member':name,'bytes':len(b),'sha256':sha(p),'member_crc32':i.CRC,'complete_member_crc_verified':True,'cache_path':p.relative_to(REPO).as_posix()});print('Verified '+name,flush=True)
                dump(out/'SONATA_download_manifest.json',report)
        report['after']=check_metadata(meta);report['status']='SELECTED_COMPLETE_MEMBERS_VERIFIED_METADATA_STABLE'
    except Exception as e:report['errors'].append(str(e));report['status']='HOLD'
    report['range_receipts']=remote.receipts;dump(out/'SONATA_download_manifest.json',report)
    print(json.dumps({'status':report['status'],'files':len(report['files']),'errors':report['errors']}),flush=True)


if __name__=='__main__':main()

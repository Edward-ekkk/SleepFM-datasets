"""Recover same-night BCG for already acquired respiration; do not count new nights."""
import json,zipfile
from pathlib import Path
from acquire_round006 import Remote
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round007';source=json.loads((out.parent/'round006/BCG_original_license_metadata.json').read_text('utf8'));f=source['files'][0];prior=json.loads((out.parent/'round006/BCG_download_manifest.json').read_text('utf8'));remote=Remote(f['download_url'],f['size']);report={'files':[],'errors':[],'new_recording_nights':0,'full_archive_md5_verified':False}
    try:
        with zipfile.ZipFile(remote) as z:
            for r in prior['files']:
                if not r['member'].endswith('_resp.csv'):continue
                name=r['member'].replace('/Reference/resp/','/BCG/').replace('_resp.csv','_BCG.csv');i=z.getinfo(name);dest=REPO/'private_cache/two_tier_round007/BCG32'/name;dest.parent.mkdir(parents=True,exist_ok=True)
                b=z.read(i);assert len(b)==i.file_size
                dest.write_bytes(b)
                report['files'].append({'member':name,'paired_respiration_member':r['member'],'bytes':len(b),'compressed_bytes':i.compress_size,'member_crc32':i.CRC,'full_member_crc_verified':True,'sha256':sha(dest),'cache_path':dest.relative_to(REPO).as_posix()})
                print(json.dumps({'paired_member':name,'bytes':len(b)}),flush=True)
                dump(out/'BCG_pairs_download_manifest.json',report)
    except Exception as e:report['errors'].append(str(e))
    report['ETag']=remote.etag;report['range_receipts']=remote.receipts;dump(out/'BCG_pairs_download_manifest.json',report)


if __name__=='__main__':main()

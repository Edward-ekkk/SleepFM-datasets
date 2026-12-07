"""Download fixed research pilots, verify pinned Git blob identity, do not rehost unlicensed raw."""
import hashlib,json,urllib.request
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round007';m=json.loads((out/'NASAL_HOLTER_source_manifest.json').read_text('utf8'));files={r['path']:r for r in m['files']};report={'ref':m['ref'],'files':[],'errors':[],'raw_rehosting_status':m['raw_rehosting_status']}
    for name in m['selected_pilots']:
        try:
            row=files[name];p=REPO/'private_cache/two_tier_round007/NASAL_HOLTER97'/name;p.parent.mkdir(parents=True,exist_ok=True);url=f"https://raw.githubusercontent.com/{m['repository']}/{m['ref']}/{name}"
            if not p.exists():
                with urllib.request.urlopen(url,timeout=45) as r:b=r.read(row['size']+1)
                assert len(b)==row['size'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['git_blob_sha1']
                p.write_bytes(b)
            b=p.read_bytes();assert len(b)==row['size'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['git_blob_sha1']
            report['files'].append({'name':name,'bytes':len(b),'url':url,'cache_path':p.relative_to(REPO).as_posix(),'sha256':sha(p),'git_blob_sha1_verified':True})
        except Exception as e:report['errors'].append({'name':name,'error':str(e)})
        dump(out/'NASAL_HOLTER_download_manifest.json',report);print(json.dumps({'files':len(report['files']),'errors':report['errors'][-1:]}),flush=True)


if __name__=='__main__':main()

"""Download fixed long-resting respiration pilots using the official SHA256 table."""
import concurrent.futures,hashlib,json,urllib.request
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round011';root=REPO/'private_cache/two_tier_round011/FANTASIA';root.mkdir(parents=True,exist_ok=True);base='https://physionet.org/files/fantasia/1.0.0/'
    records=sorted((out/'FANTASIA_RECORDS').read_text('ascii').split());assert len(records)==40
    selected=[records[i] for i in [0,len(records)//2,len(records)-1]]
    checksums={line.split()[1].lstrip('*'):line.split()[0] for line in (out/'FANTASIA_SHA256SUMS.txt').read_text('ascii').splitlines() if line.strip()}
    dump(out/'FANTASIA_pilot_selection.json',{'method':'fixed sorted first/middle/last before waveforms','all_source_records':40,'selected':selected,'subset_legacy_versions_not_new_records':True})
    report={'files':[],'errors':[]}
    def one(name):
        p=root/name
        if not p.exists():
            with urllib.request.urlopen(base+name,timeout=60) as r:b=r.read(16*1024**2+1)
            assert len(b)<=16*1024**2 and hashlib.sha256(b).hexdigest()==checksums[name];p.write_bytes(b)
        assert sha(p)==checksums[name]
        return {'filename':name,'url':base+name,'bytes':p.stat().st_size,'sha256':sha(p),'publisher_sha256_verified':True,'cache_path':p.relative_to(REPO).as_posix()}
    names=[rid+ext for rid in selected for ext in ['.hea','.dat','.ecg']]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures={pool.submit(one,n):n for n in names}
        for future in concurrent.futures.as_completed(futures):
            try:report['files'].append(future.result())
            except Exception as e:report['errors'].append({'filename':futures[future],'error':str(e)})
            report['files'].sort(key=lambda r:r['filename']);dump(out/'FANTASIA_download_manifest.json',report);print(json.dumps({'files':len(report['files']),'errors':report['errors']}),flush=True)


if __name__=='__main__':main()

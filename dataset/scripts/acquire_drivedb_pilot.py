"""Fetch official fixed first/middle/last original records; verify publisher SHA256."""
import argparse,json,shutil,urllib.request
from concurrent.futures import ThreadPoolExecutor
from stage_two_tier_payloads import REPO,dump,sha


def main():
    p=argparse.ArgumentParser();p.add_argument('--all',action='store_true');args=p.parse_args()
    out=REPO/'dataset/catalog/two_tier/round016';base=REPO/'private_cache/two_tier_round016/DRIVEDB';base.mkdir(parents=True,exist_ok=True)
    records=(out/'RECORDS').read_text().split();selected=[records[i] for i in [0,(len(records)-1)//2,len(records)-1]]
    sums={l.split()[1]:l.split()[0] for l in (out/'SHA256SUMS.txt').read_text().splitlines()}
    if not (out/'DRIVEDB_pilot_selection.json').exists():dump(out/'DRIVEDB_pilot_selection.json',{'method':'fixed lexicographic first/lower-middle/last record before waveform inspection',
         'release_record_segments':len(records),'release_experiments':17,'selected':selected,
         'split_record_mapping':{'drive17a':'drive17','drive17b':'drive17'},'selected_unique_people':None})
    if args.all:
        pilot=json.loads((out/'DRIVEDB_native_audit.json').read_text('utf8'))
        assert all(r['independent_WFDB_all_digital_samples_equal'] for r in pilot['records'])
        selected=records
    assert shutil.disk_usage(base).free-(250_000_000 if args.all else 60_000_000)>=1_000_000_000,'Keep 1GB including LFS peak'
    names=[n+ext for n in selected for ext in ['.hea','.dat']]+['RECORDS','SHA256SUMS.txt']
    def get(n):
        p=base/n;url='https://physionet.org/files/drivedb/1.0.0/'+n
        if not p.exists():
            with urllib.request.urlopen(url,timeout=60) as r,p.open('wb') as f:
                while b:=r.read(1024*1024):f.write(b)
        h=sha(p)
        if n in sums:assert h==sums[n],n
        return {'filename':n,'bytes':p.stat().st_size,'sha256':h,'publisher_sha256_verified':h==sums.get(n),
                'cache_path':p.relative_to(REPO).as_posix(),'source_url':url}
    with ThreadPoolExecutor(2) as ex:files=list(ex.map(get,names))
    dump(out/'DRIVEDB_download_manifest.json',{'files':files,'selected':selected,'status':'SELECTED_COMPLETE_BODIES_VERIFIED'})
    print(json.dumps({'files':len(files),'bytes':sum(f['bytes'] for f in files),'selected':selected}))


if __name__=='__main__':main()

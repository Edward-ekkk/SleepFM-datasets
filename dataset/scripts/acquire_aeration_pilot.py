"""Download a fixed three-trial pilot, with official hashes and a disk reserve."""
import concurrent.futures
import argparse
import hashlib
import json
import os
import shutil
import urllib.request
from stage_two_tier_payloads import REPO, dump, sha


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--clock-followup',action='store_true');args=parser.parse_args()
    out = REPO/'dataset/catalog/two_tier/round024'
    plan_name='AERATION_clock_followup_plan.json' if args.clock_followup else 'AERATION_fixed_pilot.json'
    report_name='AERATION_clock_followup_download_manifest.json' if args.clock_followup else 'AERATION_download_manifest.json'
    plan = json.loads((out/plan_name).read_text('utf8'))
    files = plan['files']; assert all('HOLD' not in f for f in files)
    cache = REPO/'private_cache/two_tier_round024/AERATION'; cache.mkdir(parents=True, exist_ok=True)
    pending = sum(f['bytes'] for f in files if not (cache/f['path']).exists())
    # Originals plus a conservative second copy for future LFS cache staging.
    assert shutil.disk_usage(cache).free - 2*pending >= 1_000_000_000
    def get(f):
        p = (cache/f['path']).resolve(); p.relative_to(cache.resolve())
        try:
            if p.exists():
                assert p.stat().st_size == f['bytes'] and sha(p) == f['sha256']
            else:
                p.parent.mkdir(parents=True, exist_ok=True); part=p.with_suffix(p.suffix+'.part')
                for attempt in range(2):
                    try:
                        h=hashlib.sha256(); n=0
                        with urllib.request.urlopen(f['source_url'],timeout=35) as r, part.open('wb') as stream:
                            while b:=r.read(1024**2):
                                if shutil.disk_usage(cache).free-len(b)<1_000_000_000:raise RuntimeError('Storage reserve reached')
                                stream.write(b); h.update(b); n+=len(b)
                                if n>f['bytes']:raise ValueError('Source body exceeds declared file size')
                        assert n==f['bytes'] and h.hexdigest()==f['sha256']
                        os.replace(part,p); break
                    except Exception:
                        if attempt==1:raise
            result={**f,'cache_path':p.relative_to(REPO).as_posix(),'official_sha256_verified':True}
            print('VERIFIED',f['path'],f['bytes'],flush=True);return result
        except Exception as exc:
            print('HOLD',f['path'],str(exc),flush=True)
            return {'path':f['path'],'HOLD':str(exc),'retry_limit':1}
    report={'source':'AERATION_2024','selected_trials':plan.get('selected_trials',[]),'files':[],
            'errors':[],'maximum_concurrent_downloads':2,'minimum_free_bytes':1_000_000_000}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        for result in executor.map(get,files):
            report['errors' if 'HOLD' in result else 'files'].append(result)
            dump(out/report_name,report)
    report['status']=('COMPLETE_CLOCK_FOLLOWUP' if args.clock_followup else 'COMPLETE_FIXED3_PILOT') if not report['errors'] else 'PARTIAL_ACQUISITION_HOLD'
    dump(out/report_name,report)


if __name__=='__main__':main()

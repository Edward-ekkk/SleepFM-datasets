"""Resumable public-file downloads, size/hash audit, and a disk reserve.

This downloads registered URLs only; it never submits access forms or executes
downloaded code. Partial and failed files never become completed records.
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import ssl
import threading
import time
import urllib.error
import urllib.parse as up
import urllib.request as ur

CONTEXT=ssl.create_default_context()
try:
    import certifi
    CONTEXT.load_verify_locations(certifi.where())
except ImportError:
    pass
LOCK=threading.Lock()
HOST_LOCKS={}
PROGRESS={}
RESERVE=12*1024**3

def safe_relative(name):
    p=PurePosixPath(str(name).replace('\\','/'))
    if not p.parts or p.is_absolute() or any(x in ('..','') for x in p.parts):raise ValueError('Unsafe file path')
    parts=[]
    for v in p.parts:
        v=re.sub(r'[<>:"|?*\x00-\x1f]','_',v).rstrip(' .')
        if not v or v.upper().split('.')[0] in ['CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]]:v='_'+v
        parts.append(v)
    return Path(*parts)

def hashes(path):
    sha=hashlib.sha256();md5=hashlib.md5()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):sha.update(b);md5.update(b)
    return {'sha256':sha.hexdigest(),'md5':md5.hexdigest()}

def download(item,root):
    path=root/'raw'/safe_relative(item['dataset_id'])/safe_relative(item['file_name'])
    path.resolve().relative_to((root/'raw').resolve())
    path.parent.mkdir(parents=True,exist_ok=True)
    part=path.with_name(path.name+'.part')
    expected=item.get('size_bytes')
    expected_present=any(item.get(a) for a in ('sha256','md5'))
    provenance=item.get('checksum_provenance',{})
    publisher_expected=any(item.get(a) and provenance.get(a)=='publisher' for a in ('sha256','md5'))
    result={**item,'local_path':str(path),'download_complete':False,'expected_checksum_verified':False,'publisher_checksum_verified':False,'checked_date':'2026-11-29','attempts':[]}
    if path.exists():
        if expected is not None and path.stat().st_size!=expected:
            return result|{'status':'existing_size_conflict_not_overwritten','observed_bytes':path.stat().st_size}
        digests=hashes(path)
        if any(item.get(a) and digests[a]!=item[a].lower() for a in ('sha256','md5')):
            return result|{'status':'existing_checksum_conflict_not_overwritten','observed_bytes':path.stat().st_size}
        result.update(digests);result.update(download_complete=True,expected_checksum_verified=expected_present,publisher_checksum_verified=publisher_expected,status='existing_size_checked_local_hash_recorded',observed_bytes=path.stat().st_size)
        return result
    host=up.urlparse(item['url']).netloc
    with LOCK:sem=HOST_LOCKS.setdefault(host,threading.Semaphore(2))
    with sem:
        for attempt in range(3):
            offset=part.stat().st_size if part.exists() else 0
            if expected and expected-offset>shutil.disk_usage(root).free-RESERVE:
                return result|{'status':'disk_capacity_deferred','partial_bytes':offset,'reason':'Preserve 12 GiB free; no completed file claimed.'}
            try:
                headers={'User-Agent':'SleepResearchDatasetAcquisition/1.0 (public research data)'}
                if offset:headers['Range']=f'bytes={offset}-'
                req=ur.Request(item['url'],headers=headers)
                started=time.monotonic();total=offset
                with ur.urlopen(req,timeout=60,context=CONTEXT) as response:
                    content_type=response.headers.get('Content-Type','')
                    if 'text/html' in content_type.lower() and not str(item['file_name']).lower().endswith(('.html','.htm')):
                        raise ValueError('HTML response instead of registered data file')
                    status=response.status
                    if offset and status==206:
                        content_range=response.headers.get('Content-Range','')
                        if not content_range.startswith(f'bytes {offset}-'):raise ValueError('Resume range did not match existing bytes')
                        mode='ab'
                    else:
                        offset=0;total=0;mode='wb'
                    result['attempts'].append({'http_status':status,'resume_offset':offset,'final_host':up.urlparse(response.geturl()).netloc,'content_type':content_type})
                    with part.open(mode) as f:
                        while True:
                            b=response.read(1024*1024)
                            if not b:break
                            if shutil.disk_usage(root).free-len(b)<RESERVE:raise OSError('disk_reserve_reached')
                            f.write(b);total+=len(b)
                            with LOCK:PROGRESS[str(path)]={'dataset_id':item['dataset_id'],'file':item['file_name'],'bytes':total,'expected':expected,'elapsed':round(time.monotonic()-started)}
                if expected is not None and total!=expected:raise ValueError(f'size mismatch: {total} != {expected}')
                digests=hashes(part)
                for algorithm in ('sha256','md5'):
                    if item.get(algorithm) and digests[algorithm]!=item[algorithm].lower():raise ValueError(algorithm+' checksum mismatch')
                os.replace(part,path)
                result.update(digests);result.update(status='downloaded_size_checked_local_hash_recorded',download_complete=True,expected_checksum_verified=expected_present,publisher_checksum_verified=publisher_expected,observed_bytes=total)
                return result
            except Exception as exc:
                result['attempts'].append({'error':str(exc),'type':type(exc).__name__})
                if isinstance(exc,ur.HTTPError) and exc.code in [401,403,404,410]:break
                if 'disk_' in str(exc) or 'checksum mismatch' in str(exc):break
                if attempt<2:time.sleep(2*(attempt+1))
        return result|{'status':'download_failed','partial_bytes':part.stat().st_size if part.exists() else 0}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--workers',type=int,default=4);args=parser.parse_args()
    args.root.mkdir(parents=True,exist_ok=True)
    items=[json.loads(l) for l in args.plan.read_text(encoding='utf-8-sig').splitlines() if l.strip()]
    keys=[(r['dataset_id'],str(safe_relative(r['file_name'])).lower()) for r in items]
    assert len(keys)==len(set(keys)),'duplicate destinations in plan'
    receipt=args.root/'catalog'/('download_receipts_'+args.plan.stem+'.jsonl');receipt.parent.mkdir(exist_ok=True)
    done=[]
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(download,item,args.root):item for item in items}
        pending=set(futures)
        while pending:
            complete,pending=cf.wait(pending,timeout=20,return_when=cf.FIRST_COMPLETED)
            for future in complete:
                result=future.result();done.append(result)
                with receipt.open('a',encoding='utf-8') as f:f.write(json.dumps(result,ensure_ascii=False)+'\n')
                print(json.dumps({'done':len(done),'total':len(items),'dataset':result['dataset_id'],'file':result['file_name'],'status':result['status'],'bytes':result.get('observed_bytes')},ensure_ascii=False),flush=True)
            if not complete:
                with LOCK:active=list(PROGRESS.values())[-6:]
                print(json.dumps({'completed':len(done),'total':len(items),'progress':active},ensure_ascii=False),flush=True)
    summary={'expected_files':len(items),'complete_files':sum(r['download_complete'] for r in done),'complete_bytes':sum(r.get('observed_bytes',0) for r in done if r['download_complete']),'statuses':{s:sum(r['status']==s for r in done) for s in sorted({r['status'] for r in done})}}
    receipt.with_suffix('.summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=='__main__':main()

"""Acquire only explicitly selected public training records, with official SHA256.

Downloads stay outside experiment_ready and do not imply model admission.
No source program is executed. Existing valid files are reused after hashing.
"""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,re,time,urllib.request
BASES={'s3_regional':'https://physionet-open.s3.us-east-1.amazonaws.com/challenge-2018/1.0.0/',
       's3_global':'https://physionet-open.s3.amazonaws.com/challenge-2018/1.0.0/',
       'physionet':'https://www.physionet.org/files/challenge-2018/1.0.0/'}
BASE=BASES['s3_regional']
CHUNK_BYTES=0


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def fetch(root,name,expected=None):
    assert not Path(name).is_absolute() and '..' not in Path(name).parts
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
    if expected and p.is_file() and sha(p)==expected:
        return {'path':name,'bytes':p.stat().st_size,'sha256':expected,'official_sha256_verified':True,'reused':True}
    errors=[];allow_resume=True
    for attempt in range(3):
        part=p.with_name(p.name+'.part')
        try:
            start=part.stat().st_size if expected and allow_resume and part.exists() else 0
            if start and sha(part)==expected:
                part.replace(p)
                return {'path':name,'bytes':p.stat().st_size,'sha256':expected,'official_sha256_verified':True,'reused':True,'recovered_complete_partial':True}
            initial_start=start;expected_size=None;requests=0
            while expected_size is None or start<expected_size:
                headers={'User-Agent':'SleepFM-public-data-audit/1.0'}
                bounded=bool(CHUNK_BYTES and expected)
                if bounded:headers['Range']=f'bytes={start}-{start+CHUNK_BYTES-1}'
                elif start:headers['Range']=f'bytes={start}-'
                req=urllib.request.Request(BASE+name,headers=headers)
                with urllib.request.urlopen(req,timeout=60) as response:
                    requests+=1
                    if response.status==206:
                        match=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',response.headers.get('Content-Range',''))
                        assert match and int(match[1])==start,'INVALID_RESUME_RANGE'
                        total=int(match[3]);end=int(match[2])+1
                        assert end==min(start+CHUNK_BYTES,total) if bounded else end==total
                        assert expected_size is None or expected_size==total,'SOURCE_SIZE_CHANGED_DURING_RANGE_TRANSFER'
                        expected_size=total;mode='ab' if start else 'wb'
                    else:
                        assert response.status==200
                        start=0;mode='wb';expected_size=int(response.headers['Content-Length']);end=expected_size
                    with part.open(mode) as out:
                        for block in iter(lambda:response.read(1024*1024),b''):out.write(block)
                assert part.stat().st_size==end,'SOURCE_RANGE_SIZE_MISMATCH'
                start=end
            assert part.stat().st_size==expected_size,'SOURCE_SIZE_MISMATCH'
            actual=sha(part)
            if expected and actual!=expected:
                allow_resume=False
                raise AssertionError('OFFICIAL_SHA256_MISMATCH_RETRY_FROM_ZERO')
            part.replace(p)
            return {'path':name,'bytes':p.stat().st_size,'sha256':actual,'official_sha256_verified':expected is not None,
              'reused':False,'download_route':BASE,'resumed_prefix_bytes':initial_start,'range_chunk_bytes':CHUNK_BYTES,'HTTP_requests':requests}
        except Exception as e:
            if getattr(e,'code',None)==416:allow_resume=False
            errors.append(type(e).__name__+': '+str(e))
            if attempt<2:time.sleep(2+attempt*3)
    raise RuntimeError(name+' '+str(errors))


def main():
    global BASE,CHUNK_BYTES
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True)
    p.add_argument('--limit',type=int,default=3);p.add_argument('--workers',type=int,default=3)
    p.add_argument('--metadata-only',action='store_true');p.add_argument('--route',choices=list(BASES),default='s3_regional')
    p.add_argument('--chunk-mib',type=int,default=0);a=p.parse_args()
    BASE=BASES[a.route];assert a.chunk_mib in [0,4,8,16,32];CHUNK_BYTES=a.chunk_mib*1024**2
    assert 1<=a.limit<=994 and 1<=a.workers<=12
    root=a.root.resolve();root.mkdir(parents=True,exist_ok=True)
    assert 'experiment_ready' not in root.parts,'CANDIDATES_MUST_STAY_OUTSIDE_EXPERIMENT_READY'
    checks=fetch(root,'SHA256SUMS.txt');expected={}
    for line in (root/'SHA256SUMS.txt').read_text().splitlines():
        h,name=line.split(maxsplit=1);name=name.lstrip('*');assert len(h)==64;expected[name]=h
    record_receipt=fetch(root,'RECORDS',expected.get('RECORDS'))
    all_records=(root/'RECORDS').read_text().splitlines();records=[r for r in all_records if r.startswith('training/')]
    assert len(records)==994 and len(set(records))==994 and sum(r.startswith('test/') for r in all_records)==989
    selected=records[:a.limit]
    names=[r+s for r in selected for s in ['.hea','.arousal','-arousal.mat']+([] if a.metadata_only else ['.mat'])]
    names+=['new-arousals.zip'];assert all(n in expected for n in names)
    receipts=[checks,record_receipt];errors=[];finished=set()
    progress_path=root/('download_progress_'+str(a.limit)+'.json')
    def progress(status):
        complete=sum(all(r+s in finished for s in ['.hea','.arousal','-arousal.mat']+([] if a.metadata_only else ['.mat'])) for r in selected)
        value={'status':status,'selected_training_records':len(selected),'records_with_all_selected_files_verified':complete,
          'verified_payload_files':len(finished),'planned_payload_files':len(names),'verified_bytes':sum(r['bytes'] for r in receipts),
          'failures':len(errors),'experiment_ready':False}
        temporary=progress_path.with_suffix('.tmp');temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(progress_path)
    progress('RUNNING')
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        work={pool.submit(fetch,root,n,expected[n]):n for n in names}
        for future in concurrent.futures.as_completed(work):
            n=work[future]
            try:r=future.result();receipts.append(r);finished.add(n);print('VERIFIED',n,r['bytes'],flush=True)
            except Exception as e:errors.append({'path':n,'error':str(e)});print('FAILED',n,flush=True)
            progress('RUNNING')
    result={'status':'SOURCE_DOWNLOAD_COMPLETE_NOT_ADMITTED' if not errors else 'SOURCE_DOWNLOAD_INCOMPLETE',
      'source_url':'https://physionet.org/content/challenge-2018/1.0.0/','training_records_official_directory':994,
      'test_records_withheld_event_truth':989,'selected_records':selected,'metadata_only':a.metadata_only,
      'official_checksum_manifest_sha256':checks['sha256'],'files':receipts,'errors':errors,'experiment_ready':False,
      'known_source_concern':'Official description calls CHEST/ABD EMG; physical respiratory-effort channel identity must be reviewed, not assumed from names.'}
    (root/('download_receipt_'+str(a.limit)+('_metadata' if a.metadata_only else '')+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    progress(result['status'])
    print(json.dumps({k:v for k,v in result.items() if k not in ['files','selected_records']}),flush=True)
    if errors:raise SystemExit(1)


if __name__=='__main__':main()

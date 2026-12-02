"""Resume public legacy objects; only a complete publisher MD5 is accepted.

The caller supplies byte-identical official V1/V2 file IDs. Failed transfers
keep their partial bytes. Versions and successful HTTP responses are never
record-level validation or experiment admission.
"""
from pathlib import Path, PurePosixPath
import hashlib,re,time,urllib.request


def digests(path):
    m,s=hashlib.md5(),hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(4*1024**2),b''):m.update(b);s.update(b)
    return m.hexdigest(),s.hexdigest()


def download(root,row,mirror=False):
    assert not mirror,'ONLY_OFFICIAL_BYTE_IDENTICAL_ALIASES'
    root=Path(root).resolve();assert 'experiment_ready' not in root.parts
    md5=row['official_md5'].lower();assert re.fullmatch('[a-f0-9]{32}',md5)
    suffix=PurePosixPath(row['path']).suffix.lower();assert suffix in ['.edf','.rml']
    size=int(row['bytes']);assert size>0
    ids=list(dict.fromkeys(row['source_file_ids']))
    assert ids and all(re.fullmatch('[a-f0-9]{24}',fid)for fid in ids)
    p=root/'objects'/(md5+suffix);p.parent.mkdir(parents=True,exist_ok=True)
    part=p.with_suffix(p.suffix+'.part');history=[]
    if p.exists():
        actual,sha=digests(p)
        assert p.stat().st_size==size and actual==md5,'EXISTING_OBJECT_CHECKSUM_MISMATCH'
        return dict(row,downloaded_path=str(p),sha256=sha,official_md5_verified=True)
    last_error=None
    for attempt in range(8):
        try:
            offset=part.stat().st_size if part.exists()else 0
            assert offset<=size,'PARTIAL_OBJECT_EXCEEDS_DECLARED_SIZE'
            if offset<size:
                requested_offset=offset
                url='https://china.scidb.cn/download?fileId='+ids[attempt%len(ids)]
                req=urllib.request.Request(url,headers={'User-Agent':'SleepFM-public-source-audit/1.0','Range':f'bytes={offset}-'})
                with urllib.request.urlopen(req,timeout=120) as response:
                    if response.status==206:
                        match=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',response.headers.get('Content-Range',''))
                        assert match,'MISSING_OR_INVALID_CONTENT_RANGE'
                        start,end,total=map(int,match.groups())
                        assert start==offset and total==size and start<=end<size,'UNEXPECTED_CONTENT_RANGE'
                        length=end-start+1;mode='ab'
                    elif response.status==200:
                        # A server may ignore Range. Write its full response from
                        # zero, never append a second copy to a partial object.
                        start=offset=0;length=size;mode='wb'
                    else:raise ValueError('EXPECTED_FULL_OR_PARTIAL_PUBLIC_PAYLOAD')
                    content_length=response.headers.get('Content-Length')
                    if content_length is not None:assert int(content_length)==length,'UNEXPECTED_CONTENT_LENGTH'
                    received=0
                    with part.open(mode) as out:
                        for b in iter(lambda:response.read(4*1024**2),b''):
                            assert received+len(b)<=length,'RESPONSE_EXCEEDS_DECLARED_RANGE'
                            out.write(b);received+=len(b)
                    assert received==length,'INCOMPLETE_RESPONSE_BODY'
                    history.append({'route':url,'requested_from':requested_offset,'response_from':start,'received_bytes':received,'http_status':response.status})
            if part.stat().st_size!=size:
                continue
            actual,sha=digests(part)
            if actual!=md5:
                # Preserve mismatching bytes in quarantine, then retry fresh.
                rejected=p.with_name(md5+'.rejected-'+sha[:16]+suffix)
                part.replace(rejected)
                raise ValueError('OFFICIAL_MD5_MISMATCH')
            part.replace(p)
            return dict(row,downloaded_path=str(p),sha256=sha,official_md5_verified=True,
                        download_route=history[-1]['route'] if history else 'resumed_complete_partial',
                        completed_response_ranges=history,resume_supported=True)
        except Exception as error:
            last_error=error
            if attempt<7:time.sleep(min(2+attempt*3,20))
    raise RuntimeError('PUBLIC_OBJECT_NOT_VERIFIED_AFTER_BOUNDED_RETRIES: '+str(last_error))

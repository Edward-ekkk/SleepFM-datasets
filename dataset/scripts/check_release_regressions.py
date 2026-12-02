"""Regression checks for checksum provenance and fail-closed release manifests."""
import hashlib,io,json,tempfile
from pathlib import Path
from unittest.mock import patch
import download_public
from verify_release import verify

ROOT=Path(__file__).resolve().parents[1]

def main():
    (ROOT/'scratch').mkdir(exist_ok=True)
    fixture=b'public-signal-fixture\x01\x02'*8
    digest=hashlib.sha256(fixture).hexdigest()
    class Response(io.BytesIO):
        status=200
        headers={'Content-Type':'application/octet-stream'}
        def geturl(self):return 'https://example.invalid/test.bin'
    results={}
    # This is a local HTTP-response double; it performs no network request.
    with tempfile.TemporaryDirectory(prefix='release_regression_',dir=ROOT/'scratch') as folder:
        root=Path(folder)
        for origin in ['local_download','publisher']:
            item={'dataset_id':'fixture','file_name':origin+'.bin','url':'https://example.invalid/test.bin','size_bytes':len(fixture),'sha256':digest,'checksum_provenance':{'sha256':origin}}
            with patch.object(download_public.ur,'urlopen',side_effect=lambda *a,**k:Response(fixture)):
                fresh=download_public.download(item,root)
            existing=download_public.download(item,root)
            for row in [fresh,existing]:
                assert row['download_complete'] and row['expected_checksum_verified']
                assert row['publisher_checksum_verified']==(origin=='publisher')
            bad=download_public.download({**item,'sha256':'0'*64},root)
            assert not bad['download_complete'] and bad['status']=='existing_checksum_conflict_not_overwritten'
            assert (root/'raw/fixture'/item['file_name']).read_bytes()==fixture
            results[origin+'_fresh_existing_and_mismatch']=True
        catalog=root/'catalog';catalog.mkdir(exist_ok=True);manifest=catalog/'payloads.jsonl'
        for name,rows in [('empty',[]),('duplicates',[{'path':'dataset/a'},{'path':'dataset/a'}]),('traversal',[{'path':'dataset/../../escape','bytes':1,'sha256':digest}])]:
            manifest.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
            try:verify(root)
            except ValueError:results[name+'_rejected']=True
            else:raise AssertionError(name+' was incorrectly accepted')
    report={'checks':results,'all_passed':all(results.values()),'network_requests_performed':False}
    (ROOT/'qc/release_regression_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':main()

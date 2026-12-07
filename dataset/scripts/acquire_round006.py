"""Continue useful partial acquisition with original checksums and bounded transfers."""
import argparse,hashlib,json,urllib.request,concurrent.futures,io,zipfile
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha

OUT=REPO/'dataset/catalog/two_tier/round006'
CACHE=REPO/'private_cache/two_tier_round006'

def get(url,limit=20*1024**2,headers=None):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers or {}),timeout=45) as r:
        b=r.read(limit+1)
        if len(b)>limit:raise ValueError('Bounded response exceeded')
        return b

def capno():
    source=json.loads((OUT.parent/'round005/CAPNOBASE_RR_source_manifest.json').read_text('utf8'))
    rows=sorted([r for r in source['files'] if r['filename'].endswith('_8min.mat')],key=lambda x:x['filename']);assert len(rows)==42
    prior=json.loads((OUT.parent/'round005/CAPNOBASE_download_manifest.json').read_text('utf8'))['files'];old={r['filename']:r for r in prior}
    report={'source':'https://doi.org/10.5683/SP2/NLB8IT','files':[],'errors':[],'research_only_raw_rehosting_hold':True}
    def one(r):
        if r['restricted']:raise ValueError('Unexpected restricted file')
        url='https://borealisdata.ca/api/access/datafile/'+str(r['id'])
        p=(REPO/'private_cache/two_tier_round005/CAPNOBASE' if r['filename'] in old else CACHE/'CAPNOBASE')/r['filename'];p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():
            b=get(url,limit=r['bytes']+1)
            assert len(b)==r['bytes'] and hashlib.md5(b).hexdigest()==r['checksum']['value']
            p.write_bytes(b)
        b=p.read_bytes();assert len(b)==r['bytes'] and hashlib.md5(b).hexdigest()==r['checksum']['value']
        return {'filename':r['filename'],'cache_path':p.relative_to(REPO).as_posix(),'url':url,'bytes':len(b),'sha256':sha(p),'publisher_md5':r['checksum']['value'],'publisher_md5_match':True,'previously_held_pilot':r['filename'] in old,'raw_public_rehosting_status':'HOLD_NOT_EXPLICIT_IN_CAPTURED_CUSTOM_TERMS'}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures={pool.submit(one,r):r for r in rows}
        for f in concurrent.futures.as_completed(futures):
            try:report['files'].append(f.result())
            except Exception as e:report['errors'].append({'filename':futures[f]['filename'],'error':str(e)})
            report['files'].sort(key=lambda x:x['filename']);dump(OUT/'CAPNOBASE_download_manifest.json',report)
            print(json.dumps({'source':'CAPNOBASE','files':len(report['files']),'errors':len(report['errors'])}),flush=True)
    report['new_acquired_files']=sum(not x['previously_held_pilot'] for x in report['files']);dump(OUT/'CAPNOBASE_download_manifest.json',report)

class Remote(io.RawIOBase):
    def __init__(self,url,size):self.url=url;self.size=size;self.pos=0;self.etag=None;self.receipts=[]
    def seekable(self):return True
    def readable(self):return True
    def tell(self):return self.pos
    def seek(self,n,whence=0):
        self.pos=n if whence==0 else self.pos+n if whence==1 else self.size+n
        if not 0<=self.pos<=self.size:raise ValueError('Out of archive range')
        return self.pos
    def read(self,n=-1):
        n=min(self.size-self.pos,n if n>=0 else self.size-self.pos)
        if not n:return b''
        if not 0<n<=16*1024**2:raise ValueError('Range larger than transfer limit')
        start=self.pos;end=start+n-1;headers={'Range':f'bytes={start}-{end}'}
        if self.etag:headers['If-Match']=self.etag
        with urllib.request.urlopen(urllib.request.Request(self.url,headers=headers),timeout=45) as r:
            if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {start}-{end}/{self.size}':raise ValueError('Range not honored')
            tag=r.headers.get('ETag')
            if not tag or (self.etag is not None and tag!=self.etag):raise ValueError('Archive entity changed')
            self.etag=tag;b=r.read(n+1)
        if len(b)!=n:raise ValueError('Incomplete range')
        self.pos+=n;self.receipts.append({'start':start,'bytes':n,'sha256':hashlib.sha256(b).hexdigest()});return b

def bcg():
    origin=Path('D:/Prof.Meng/Sleep/outputs/dataset_acquisition_20261129/event2000/discovery_primary/round114/figshare_26013157.json')
    meta=json.loads(origin.read_text('utf8'));f=meta['files'][0];assert meta['license']['name']=='CC BY 4.0'
    dump(OUT/'BCG_original_license_metadata.json',meta)
    remote=Remote(f['download_url'],f['size']);report={'files':[],'source_url':f['download_url'],'source_archive_md5':f['computed_md5'],'full_archive_md5_verified':False,'rights_evidence':'BCG_original_license_metadata.json','errors':[]}
    try:
        with zipfile.ZipFile(remote) as z:
            rows=sorted([i for i in z.infolist() if '/resp/' in i.filename and i.filename.endswith('.csv')],key=lambda i:i.filename)
            selected=[rows[i] for i in [0,len(rows)//2,len(rows)-1]]
            info=[i for i in z.infolist() if i.filename.endswith('.m') or i.filename.endswith('.xlsx')]
            dump(OUT/'BCG_pilot_selection.json',{'method':'fixed first/middle/last respiration members sorted before waveform inspection','total_resp_members':len(rows),'selected':[i.filename for i in selected]})
            for i in selected+info:
                p=CACHE/'BCG32'/i.filename;p.resolve().relative_to((CACHE/'BCG32').resolve());p.parent.mkdir(parents=True,exist_ok=True)
                # ZipExtFile verifies complete member CRC; never fetch the full 1.6 GB archive.
                b=z.read(i)
                assert len(b)==i.file_size
                if p.exists():assert sha(p)==hashlib.sha256(b).hexdigest()
                else:p.write_bytes(b)
                report['files'].append({'member':i.filename,'bytes':len(b),'compressed_bytes':i.compress_size,'sha256':sha(p),'member_crc32':i.CRC,'full_member_crc_verified':True,'cache_path':p.relative_to(REPO).as_posix()})
                print(json.dumps({'source':'BCG32','member':i.filename,'bytes':len(b)}),flush=True)
    except Exception as e:report['errors'].append(str(e))
    report['ETag']=remote.etag;report['range_receipts']=remote.receipts;dump(OUT/'BCG_download_manifest.json',report)

def zenodo():
    for rid in ['19115193','19235325']:
        try:
            meta=json.loads(get('https://zenodo.org/api/records/'+rid));dump(OUT/(rid+'_primary.json'),meta)
            print(json.dumps({'zenodo':rid,'title':meta['metadata']['title'],'license':meta['metadata'].get('license'),'files':[(f['key'],f['size']) for f in meta['files']],'latest':meta['links'].get('latest')}),flush=True)
        except Exception as e:dump(OUT/(rid+'_access_issue.json'),{'error':str(e)});print(json.dumps({'zenodo':rid,'error':str(e)}),flush=True)

def rsa():
    meta=json.loads((OUT/'19115193_latest_primary.json').read_text('utf8'))
    assert meta['id']==23820925 and meta['metadata']['license']['id']=='cc-by-4.0'
    report={'source_record':'23820925','source_concept':meta.get('conceptrecid'),'files':[],'errors':[]}
    for f in sorted(meta['files'],key=lambda f:f['size']):
        try:
            p=CACHE/'PACED_FREE_RSA'/f['key'];p.parent.mkdir(parents=True,exist_ok=True)
            if not p.exists():
                b=get(f['links']['self'],limit=f['size']+1)
                assert len(b)==f['size'] and 'md5:'+hashlib.md5(b).hexdigest()==f['checksum']
                p.write_bytes(b)
            assert p.stat().st_size==f['size'] and 'md5:'+hashlib.md5(p.read_bytes()).hexdigest()==f['checksum']
            report['files'].append({'filename':f['key'],'url':f['links']['self'],'bytes':f['size'],'sha256':sha(p),'publisher_checksum':f['checksum'],'publisher_checksum_verified':True,'cache_path':p.relative_to(REPO).as_posix()})
        except Exception as e:report['errors'].append({'file':f['key'],'error':str(e)})
        dump(OUT/'RSA_download_manifest.json',report);print(json.dumps({'source':'PACED_FREE_RSA','files':len(report['files']),'errors':report['errors'][-1:]}),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('task',choices=['capno','bcg','zenodo','rsa']);a=p.parse_args();globals()[a.task]()

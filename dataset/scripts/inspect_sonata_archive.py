"""Inspect an immutable Zenodo record with explicit limits when HTTP omits ETag.

This does not certify the full archive MD5. Metadata identity is checked before
and after reads; future selected members require their complete ZIP CRC checks.
"""
import hashlib,io,json,urllib.request,zipfile
from stage_two_tier_payloads import REPO,dump

OUT=REPO/'dataset/catalog/two_tier/round010'


class VersionedRange(io.RawIOBase):
    def __init__(self,url,size):self.url=url;self.size=size;self.pos=0;self.receipts=[];self.etags=set()
    def seekable(self):return True
    def readable(self):return True
    def tell(self):return self.pos
    def seek(self,n,whence=0):
        self.pos=n if whence==0 else self.pos+n if whence==1 else self.size+n
        if not 0<=self.pos<=self.size:raise ValueError('Out of range')
        return self.pos
    def read(self,n=-1):
        n=min(self.size-self.pos,n if n>=0 else self.size-self.pos)
        if not n:return b''
        if not 0<n<=16*1024**2:raise ValueError('Bound exceeded')
        start=self.pos;end=start+n-1
        req=urllib.request.Request(self.url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
        with urllib.request.urlopen(req,timeout=40) as r:
            if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {start}-{end}/{self.size}':raise ValueError('Wrong range')
            tag=r.headers.get('ETag')
            if tag:self.etags.add(tag)
            if len(self.etags)>1:raise ValueError('Entity changed')
            b=r.read(n+1)
        if len(b)!=n:raise ValueError('Incomplete range')
        self.pos+=n;self.receipts.append({'start':start,'bytes':n,'sha256':hashlib.sha256(b).hexdigest(),'etag':tag});return b


def check_metadata(snapshot):
    with urllib.request.urlopen('https://zenodo.org/api/records/22641079',timeout=40) as r:now=json.load(r)
    expected=snapshot['files'][0];actual=now['files'][0]
    assert now['id']==snapshot['id'] and all(actual[k]==expected[k] for k in ['id','key','size','checksum'])
    return {'record_id':now['id'],'file_id':actual['id'],'bytes':actual['size'],'publisher_checksum':actual['checksum'],'checked_against_fixed_snapshot':True}


def main():
    snapshot=json.loads((OUT/'SONATA_primary.json').read_text('utf8'));f=snapshot['files'][0];remote=VersionedRange(f['links']['self'],f['size']);report={'status':'RUNNING','full_archive_md5_verified':False,'http_etag_not_supplied':True,'previous_error_clarification':'First strict reader rejected absent ETag; no actual archive mutation was observed.','before':check_metadata(snapshot)}
    try:
        with zipfile.ZipFile(remote) as z:
            report['members']=[{'name':i.filename,'bytes':i.file_size,'compressed_bytes':i.compress_size,'crc32':i.CRC} for i in z.infolist()]
        report['after']=check_metadata(snapshot);report['status']='VERSION_METADATA_STABLE_INVENTORY_ONLY'
    except Exception as e:report['status']='HOLD';report['error']=str(e)
    report['range_receipts']=remote.receipts;dump(OUT/'SONATA_versioned_inventory.json',report)
    print(json.dumps({'status':report['status'],'members':len(report.get('members',[])),'first':report.get('members',[])[:10],'error':report.get('error')}),flush=True)


if __name__=='__main__':main()

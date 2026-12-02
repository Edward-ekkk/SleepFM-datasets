"""Deterministic transport failure checks; never contacts a data provider."""
from pathlib import Path
from unittest.mock import patch
import hashlib,io,tempfile,unittest
import download_psgaudio_legacy_objects as transfer


class Response:
    def __init__(self,data,status,headers,interrupt=False):
        self.stream=io.BytesIO(data);self.status=status;self.headers=headers
        self.interrupt=interrupt;self.reads=0
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def read(self,n):
        self.reads+=1
        if self.interrupt:
            if self.reads==1:return self.stream.read(37)
            raise OSError('simulated interrupted response')
        return self.stream.read(n)


class TransferGuards(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='legacy-transfer-')
        self.root=Path(self.temp.name);self.addCleanup(self.temp.cleanup)
        self.payload=b'fixture original bytes '+bytes(range(256))*41
        self.md5=hashlib.md5(self.payload).hexdigest()
        self.row={'path':'/V1/APNEA_EDF/fixture/fixture.edf','bytes':len(self.payload),
                  'official_md5':self.md5,'source_file_ids':['1'*24,'2'*24]}
        (self.root/'objects').mkdir()
        self.obj=self.root/'objects'/(self.md5+'.edf')
        self.part=self.obj.with_suffix('.edf.part')
        self.part.write_bytes(self.payload[:23]);self.calls=[]
        self.sleep=patch.object(transfer.time,'sleep',lambda _:None)
        self.sleep.start();self.addCleanup(self.sleep.stop)

    def response(self,request,*,interrupt=False,ignore_range=False,bad_md5=False,bad_range=False):
        offset=int(request.headers['Range'].split('=')[1].split('-')[0])
        self.calls.append((offset,request.full_url))
        if ignore_range or bad_md5:
            data=b'X'*len(self.payload) if bad_md5 else self.payload
            return Response(data,200,{'Content-Length':str(len(data))})
        return Response(self.payload[offset:],206,
            {'Content-Range':f'bytes {offset+int(bad_range)}-{len(self.payload)-1}/{len(self.payload)}',
             'Content-Length':str(len(self.payload)-offset)},interrupt)

    def test_interruption_resumes_saved_bytes_and_rotates_official_alias(self):
        with patch.object(transfer.urllib.request,'urlopen',
                lambda req,timeout:self.response(req,interrupt=not self.calls)):
            result=transfer.download(self.root,self.row)
        self.assertEqual([x[0]for x in self.calls],[23,60])
        self.assertNotEqual(self.calls[0][1],self.calls[1][1])
        self.assertEqual(self.obj.read_bytes(),self.payload)
        self.assertEqual(result['sha256'],hashlib.sha256(self.payload).hexdigest())

    def test_ignored_range_restarts_instead_of_appending(self):
        with patch.object(transfer.urllib.request,'urlopen',
                lambda req,timeout:self.response(req,ignore_range=True)):
            result=transfer.download(self.root,self.row)
        self.assertEqual(self.obj.read_bytes(),self.payload)
        self.assertEqual(result['completed_response_ranges'][0]['requested_from'],23)
        self.assertEqual(result['completed_response_ranges'][0]['response_from'],0)

    def test_malformed_range_never_changes_saved_prefix(self):
        with patch.object(transfer.urllib.request,'urlopen',
                lambda req,timeout:self.response(req,bad_range=True)):
            with self.assertRaises(RuntimeError):transfer.download(self.root,self.row)
        self.assertEqual(len(self.calls),8)
        self.assertFalse(self.obj.exists())
        self.assertEqual(self.part.read_bytes(),self.payload[:23])

    def test_checksum_mismatch_is_preserved_then_retried_from_zero(self):
        with patch.object(transfer.urllib.request,'urlopen',
                lambda req,timeout:self.response(req,bad_md5=not self.calls)):
            transfer.download(self.root,self.row)
        self.assertEqual([x[0]for x in self.calls],[23,0])
        self.assertEqual(self.obj.read_bytes(),self.payload)
        rejected=list((self.root/'objects').glob('*.rejected-*.edf'))
        self.assertEqual(len(rejected),1)
        self.assertEqual(rejected[0].read_bytes(),b'X'*len(self.payload))

    def test_repeated_bad_checksum_never_creates_verified_object(self):
        with patch.object(transfer.urllib.request,'urlopen',
                lambda req,timeout:self.response(req,bad_md5=True)):
            with self.assertRaises(RuntimeError):transfer.download(self.root,self.row)
        self.assertEqual(len(self.calls),8)
        self.assertFalse(self.obj.exists())


if __name__=='__main__':unittest.main()

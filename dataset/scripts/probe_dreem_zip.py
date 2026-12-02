"""Inspect one complete HDF5 member from the official DOD-O ZIP via HTTP Range.

The ZIP member CRC is checked; the whole-archive publisher MD5 is NOT checked.
This is a schema probe only and cannot authorize experiment admission.
AppleDouble/resource forks are excluded. No source program is executed.
"""
from pathlib import Path
import argparse,hashlib,json,struct,urllib.request,zlib
import h5py

URL='https://zenodo.org/api/records/15900394/files/dodo.zip/content'
SIZE=36184521821


def response(start,end):
    req=urllib.request.Request(URL,headers={'Range':f'bytes={start}-{end}','Cache-Control':'no-cache'})
    f=urllib.request.urlopen(req,timeout=120)
    assert f.status==206 and f.headers.get('Content-Range')==f'bytes {start}-{end}/{SIZE}', 'RANGE_NOT_HONORED'
    return f


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();assert 'experiment_ready' not in out.parts;out.mkdir(parents=True,exist_ok=True)
    entries=json.loads(a.inventory.read_text())
    valid=[r for r in entries if r['name'].startswith('dodo/') and r['name'].endswith('.h5') and not Path(r['name']).name.startswith('._')]
    assert len(valid)==56
    row=min(valid,key=lambda r:r['compressed_bytes']);at=row['local_header_offset']
    with response(at,at+29) as f:header=f.read()
    v=struct.unpack('<IHHHHHIIIHH',header);assert v[0]==0x04034b50 and not v[2]&1 and v[3]==row['compression']==8
    start=at+30+v[-2]+v[-1];end=start+row['compressed_bytes']-1
    target=out/Path(row['name']).name;part=target.with_suffix('.h5.part')
    crc=0;total=0;received=0;sha=hashlib.sha256();decoder=zlib.decompressobj(-15)
    with response(start,end) as f,part.open('wb') as dest:
        for compressed in iter(lambda:f.read(4*1024**2),b''):
            received+=len(compressed);b=decoder.decompress(compressed);total+=len(b)
            assert total<=row['uncompressed_bytes']
            dest.write(b);crc=zlib.crc32(b,crc);sha.update(b)
        b=decoder.flush();dest.write(b);total+=len(b);crc=zlib.crc32(b,crc);sha.update(b)
    assert decoder.eof and not decoder.unused_data and received==row['compressed_bytes']
    assert total==row['uncompressed_bytes'] and crc==row['crc32'],'ZIP_MEMBER_INTEGRITY_MISMATCH'
    part.replace(target);tree=[]
    with h5py.File(target,'r') as h:
        def visit(name,obj):
            if isinstance(obj,h5py.Dataset):tree.append({'path':name,'shape':list(obj.shape),'dtype':str(obj.dtype),'attribute_keys':list(obj.attrs)})
        h.visititems(visit);root_keys=list(h);root_attribute_keys=list(h.attrs)
    result={'status':'SCHEMA_PROBE_COMPLETE_NOT_ADMITTED','source_url':URL,'original_non_resource_fork_HDF_members':56,
      'member':row,'decoded_sha256':sha.hexdigest(),'member_crc_verified':True,'whole_archive_official_MD5_verified':False,
      'root_keys':root_keys,'root_attribute_keys':root_attribute_keys,'datasets':tree,'experiment_ready':False}
    (out/'schema_probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()

from pathlib import Path
import hashlib, json, requests, collections, numpy as np
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
base = Path(__file__).resolve().parent
name = 'nicholasohjj/cpap'
def read(url):
    r=requests.get(url,timeout=(8,30))
    r.raise_for_status()
    return r
repo={'html_url':'https://github.com/'+name}
sha='f48ce57eba20854f6800a63733356095fd348338'
directory='public/sample-data/20260712/'
tree=read('https://api.github.com/repos/'+name+'/git/trees/'+sha+'?recursive=1').json()
assert not tree['truncated']
files=[v for v in tree['tree'] if v['path'].startswith(directory) and v['path'].endswith(('.edf','.crc'))]
assert len(files)==10
def inspect(entry):
    url='https://raw.githubusercontent.com/'+name+'/'+sha+'/'+entry['path']
    r=read(url)
    data=r.content
    assert len(data)==entry['size']
    object_id=hashlib.sha1(('blob '+str(len(data))+'\x00').encode()+data).hexdigest()
    assert object_id==entry['sha']
    output={'url':url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'http':r.status_code,'git_length_match':True,'git_blob_verified':object_id}
    if entry['path'].endswith('.crc'):return output
    start=datetime.strptime(data[168:184].decode(),'%d.%m.%y%H.%M.%S')
    start_offset=(start-datetime.strptime(Path(entry['path']).name[:15],'%Y%m%d_%H%M%S')).total_seconds()
    ns=int(data[252:256])
    header_len=int(data[184:192])
    n=int(data[236:244]); sec=float(data[244:252]); offset=256
    fields=[]
    for width in [16,80,8,8,8,8,8,80,8,32]:
        fields.append([data[offset+i*width:offset+(i+1)*width].decode('latin1').strip() for i in range(ns)])
        offset+=ns*width
    samples=list(map(int,fields[8]))
    assert header_len==offset and len(data)==header_len+2*n*sum(samples)
    a=np.frombuffer(data,dtype='<i2',offset=header_len).reshape((n,sum(samples)))
    output.update(start_offset_from_filename_seconds=start_offset,records=n,record_seconds=sec,nominal_seconds=sec*n,channels=[])
    col=0
    for i,label in enumerate(fields[0]):
        vals=a[:,col:col+samples[i]].flatten()
        col+=samples[i]
        info={'label':label,'unit':fields[2][i],'hz':samples[i]/sec if sec>0 else None}
        if 'Annotation' in label:
            ann=collections.Counter()
            for z in vals.tobytes().split(b'\x00'):
                for desc in z.split(b'\x14')[1:]:
                    if desc:ann[desc.decode('latin1')]+=1
            info={'label':label,'annotation_count':dict(ann)}
        else:
            info['unique_values']=len(np.unique(vals))
            if 'SpO2' in label or 'SaO2' in label:
                pmin,pmax,dmin,dmax=map(float,[fields[k][i] for k in (3,4,5,6)])
                phys=(vals.astype(float)-dmin)*(pmax-pmin)/(dmax-dmin)+pmin
                info['total_samples']=len(vals)
                info['samples_in_0_exclusive_100_inclusive']=int(((phys>0)&(phys<=100)).sum())
        output['channels'].append(info)
    return output
with ThreadPoolExecutor(4) as pool: results=list(pool.map(inspect,files))
summary={'provider_repository':repo['html_url'],'pinned_commit':sha,'sample_directory':repo['html_url']+'/tree/'+sha+'/'+directory,'files':results}
import sys
out=Path(sys.argv[1])
out.write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
for r in results:
    if 'channels' in r:print(r['url'].split('_')[-1],r['nominal_seconds'],[x['label'] for x in r['channels']])

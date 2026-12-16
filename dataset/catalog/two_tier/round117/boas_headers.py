"""Check group-level sensor flags against EDF headers, without saving waveforms."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha1, sha256
from io import StringIO
import re
import requests

branch='https://raw.githubusercontent.com/OpenNeuroDatasets/ds005555/main/'
objects={'participants.tsv':'48c6ca97f60c9f3b38f0c13f4b7f3dbfd2064a35','channels.tsv':'472b5d616cbcd66105a804214e6a6033b3f79655','README':'a94a598e8127c680a1b48df7a60879d6bc0723ef'}
prefix='https://s3.amazonaws.com/openneuro.org/ds005555/'
def edf(item):
    rec,dual=item
    assert re.fullmatch('sub-[0-9]+',rec)
    url=f'{prefix}{rec}/eeg/{rec}_task-Sleep_acq-psg_eeg.edf'
    result=dict(record=rec,dual_group=dual,url=url)
    try:
        with requests.get(url,headers={'Range':'bytes=0-8191','Accept-Encoding':'identity'},timeout=(8,22),stream=True)as res:
            result['status']=res.status_code
            assert res.status_code==206
            assert res.headers['Content-Range'].startswith('bytes 0-8191/')
            size=int(res.headers['Content-Range'].split('/')[-1])
            body=res.raw.read(8192)
            assert len(body)==8192
            n=int(body[252:256])
            hdr=int(body[184:192])
            assert hdr==256*(n+1)<=8192 and n>0
            duration=float(body[244:252])
            records=int(body[236:244])
            assert records>0 and duration>0
            pos=256
            fields=[]
            for width in [16,80,8,8,8,8,8,80,8,32]:
                fields.append([body[p:p+width].strip() for p in range(pos,pos+width*n,width)])
                pos+=width*n
            assert pos==hdr and size==hdr+records*sum(map(int,fields[8]))*2
            channels={}
            for j,b in enumerate(fields[0]):
                k=b.decode('latin1')
                if k not in ['PSG_ABD','PSG_THOR','PSG_THER','PSG_CAN','PSG_SPO2']:continue
                assert k not in channels
                pm,px,dm,dx=[float(fields[m][j])for m in (3,4,5,6)]
                channels[k]=dict(hz=int(fields[8][j])/duration,unit=fields[2][j].decode('latin1'),
                                 physical_range=[pm,px],nondegenerate=pm!=px and dm<dx)
            group=set(['PSG_ABD','PSG_THOR','PSG_THER','PSG_SPO2'])
            result.update(header_sha256=sha256(body[:hdr]).hexdigest(),header_bytes=hdr,file_bytes=size,seconds=duration*records,
                          channels=channels,required_names=group<=channels.keys(),four_nonconstant_scales=all(channels.get(k,{}).get('nondegenerate',False)for k in group),
                          dual_scales=all(channels.get(k,{}).get('nondegenerate',False)for k in group|{'PSG_CAN'}))
    except Exception as e:result['error']=type(e).__name__
    return result

def inventory():
    tables={}
    for f,h in objects.items():
        r=requests.get(branch+f,timeout=(10,30))
        r.raise_for_status()
        v=r.content
        assert sha1(b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()==h, f
        if f.endswith('.tsv'):tables[f]=list(csv.DictReader(StringIO(v.decode('utf-8-sig')),delimiter='\t'))
    ids={r['participant_id']:r['pid']for r in tables['participants.tsv']}
    data=tables['channels.tsv']
    assert len(ids)==len(data)==len({t['REC']for t in data})==128 and ids.keys()=={t['REC']for t in data}
    assert len(set(ids.values()))==100
    selected=[(r['REC'],r['PSG_CAN']=='1')for r in data if all(r[k]=='1'for k in ['PSG_BELTS','PSG_THER','PSG_PPG'])]
    assert len(selected)==49 and sum(x[1]for x in selected)==19
    return ids,selected

def tally(ids,rows):
    def count(sub):
        return dict(recordings=len(sub),distinct_pid=len({ids[r['record']]for r in sub}))
    out={'flags':count(rows),'both_flags':count([r for r in rows if r['dual_group']])}
    for k in ['required_names','four_nonconstant_scales','dual_scales']:
        out[k]=count([r for r in rows if r.get(k)])
    out['incomplete_headers']=sum('error'in r for r in rows)
    return out

if __name__=='__main__':
    ids,items=inventory()
    with ThreadPoolExecutor(4)as pool:
        rows=list(pool.map(edf,items))
    print(tally(ids,rows))

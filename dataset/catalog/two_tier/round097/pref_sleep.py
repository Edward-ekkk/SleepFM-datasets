"""Static inspection of prefSLEEP-8. Executable archive members are never imported."""
from collections import Counter
from io import BytesIO,StringIO
import csv,sys,json
from pathlib import Path
from hashlib import md5,sha256
from zipfile import ZipFile
import numpy as np
from verify_psgipa import get,HERE

def check(work):
    work.mkdir(parents=True,exist_ok=True)
    item=next(r for r in json.loads((HERE/'receipts.json').read_bytes())if r['id']=='prefzip')
    b=get(work,item['url'],item['sha256'])
    assert len(b)==item['size'] and md5(b).hexdigest()==item['md5'].split(':')[-1]
    results=[]
    with ZipFile(BytesIO(b))as z:
        assert sum(v.file_size for v in z.infolist())<1500000000 and not z.testzip()
        for name in sorted(n for n in z.namelist()if n.endswith('.edf')):
            rid=Path(name).stem
            v=z.read(name)
            assert int(v[184:192])==768 and int(v[252:256])==2
            order=[v[i:i+16].decode().strip()for i in (256,272)]
            channels=['EEG L','EEG R']
            assert sorted(order)==channels
            n,sec=int(v[236:244]),int(v[244:252])
            sizes=[int(v[i:i+8])for i in (688,696)]
            assert sizes[0]==sizes[1]
            raw=np.frombuffer(v,dtype='<i2',offset=768).reshape(n,2,sizes[0])[:,[order.index(k)for k in channels],:]
            def labels(tag):
                rows=list(csv.DictReader(StringIO(z.read('annotations/sleep_stages/'+rid+'_sleep_stages'+tag+'.csv').decode('utf-8-sig'))))
                assert [int(u['epoch'])for u in rows]==list(range(1,len(rows)+1))
                return rows
            a,c,x=[labels(t)for t in ('_at','_js','')]
            assert len(a)==len(c)==len(x)
            same=sum(v['sleep_stage']==w['sleep_stage']for v,w in zip(a,c))
            flags=Counter(r['arousal_artifact_flag']for r in x)
            assert set(flags)<={'0','1'}
            results.append(dict(recording=rid,edf_sha256=sha256(v).hexdigest(),sampling_hz=sizes[0]/sec,seconds=n*sec,
                native_order=order,variable_channels=[bool(np.ptp(raw[:,j].astype('int32')))for j in range(2)],
                epochs=len(x),seconds_minus_scored=n*sec-len(x)*30,combined_flags=flags['1'],two_scorer_same_stage=same))
    assert len(results)==len({v['edf_sha256']for v in results})==8
    return dict(records=results,totals={k:sum(v[k]for v in results)for k in ['seconds','epochs','combined_flags','two_scorer_same_stage']})

if __name__=='__main__':
    assert __debug__
    (HERE/'pref_sleep.json').write_text(json.dumps(check(Path(sys.argv[1])),indent=2)+'\n',encoding='utf8',newline='\n')

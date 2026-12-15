"""Look for movement of the *same device's* other sampled outputs during interior SpO2 zeros."""
from pathlib import Path
import argparse,json
from collections import Counter
import numpy as np
from read_devices import HERE,load_raw,runs,digest

def examine(work):
    base=json.loads((HERE/'raw_devices.json').read_bytes())
    hashes={r['path']:r['sha256']for r in json.loads((HERE/'verified_files.json').read_bytes())}
    rows=[]
    total=Counter()
    for row in base['records']:
        if row['device']!='SOT':continue
        f='raw_data/'+row['record']+'_SOT.edf'
        p=work/f
        assert digest(p.read_bytes())==hashes[f]
        lead,_=load_raw(p,['SpO2','Puls','Pleth','EKG'])
        rate,x=lead['SpO2']
        assert rate==4 and lead['Puls'][0]==rate
        def varying(key):
            hz,y=lead[key]
            assert hz%rate==0 and len(y)==len(x)*(hz//rate)
            return np.ptp(y.reshape(len(x),int(hz/rate)),axis=1)>0
        pleth=varying('Pleth')
        ecg=varying('EKG')
        pulse=lead['Puls'][1]
        internal=np.zeros(len(x),bool)
        for a,b in runs(x==0):
            if a>0 and b<len(x):internal[a:b]=True
        assert int(internal.sum())==row['signals']['SpO2']['zero_samples_inside']
        assert np.allclose(x*4095/128,np.rint(x*4095/128),rtol=0,atol=1e-9)
        table=dict(interior_bins=int(internal.sum()),
                   pulse_zero=int((internal&(pulse==0)).sum()),
                   pleth_changes=int((pleth&internal).sum()),
                   ecg_changes=int((ecg&internal).sum()),
                   both_change=int((ecg&pleth&internal).sum()),
                   neither_changes=int((~ecg&~pleth&internal).sum()),
                   pulse_zero_both_change=int((ecg&pleth&internal&(pulse==0)).sum()),
                   above_100=int((x>100).sum()))
        hi=np.unique(np.rint(x[x>100]*4095/128).astype(int))
        assert set(hi.tolist())<={3200}
        total.update(table)
        rows.append(dict(id=row['record'],**table))
    assert len(rows)==13 and total['interior_bins']==base['interior_zero_seconds']*4
    return dict(bin_seconds=.25,totals=total,records=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    result=examine(p.parse_args().work)
    (HERE/'coincident.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(result['totals'])

"""Compare calibrated sample values at each lead's original frequency with MNE."""
import argparse,json
from pathlib import Path
import warnings
import mne,numpy as np
from read_devices import load_raw,digest,HERE

def verify(work):
    rows=[]
    hashes={r['path']:r['sha256']for r in json.loads((HERE/'verified_files.json').read_bytes())}
    for key in sorted(hashes):
        if not key.endswith(('_HX.edf','_SOT.edf')):continue
        labels=['4129:resp_thorac','4130:resp_abdomi'] if key.endswith('_HX.edf') else ['SpO2']
        p=work/key
        assert digest(p.read_bytes())==hashes[key]
        arrays,_=load_raw(p,labels)
        with warnings.catch_warnings(record=True) as warnings_list:
            raw=mne.io.read_raw_edf(p,include=labels,preload=True,verbose='ERROR')
            try:
                for name in labels:
                    rate,values=arrays[name]
                    ref=raw.get_data(picks=[name])[0]
                    assert raw.info['sfreq']==rate and ref.shape==values.shape
                    delta=float(np.max(np.abs(ref-values)))
                    assert delta<1e-7 and np.array_equal(ref==0,values==0)
                    rows.append(dict(file=key,channel=name,fs=rate,samples=len(ref),max_error=delta))
            finally:
                raw.close()
    assert len(rows)==39
    return dict(mne=mne.__version__,matches=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    out=verify(p.parse_args().work)
    (HERE/'edf_check.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8',newline='\n')
    print(len(out['matches']),max(x['max_error'] for x in out['matches']))

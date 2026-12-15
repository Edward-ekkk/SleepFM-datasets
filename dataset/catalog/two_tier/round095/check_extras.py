"""Check the pilot comparisons and publication attachments without running supplied code."""
from signals import get, info, save
from io import BytesIO
from pathlib import Path
from scipy.io import loadmat
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import numpy as np
import sys

def main(work):
    work.mkdir(parents=True, exist_ok=True)
    refs=info()
    pairs={}
    for r in refs['pilot_checks']:
        b=get(work,r)
        if r['i']==39:
            names=['x_data','x_test']
            m=loadmat(BytesIO(b), variable_names=names)
            shapes={k:list(m[k].shape) for k in names}
        else:
            x=np.loadtxt(BytesIO(b),delimiter=',')
            pairs.setdefault(r['path'][-6:-4],{})[r['i']]=x
    results={}
    for subject,p in sorted(pairs.items()):
        assert set(p)=={28,29}
        results[subject]=dict(shapes=[list(p[j].shape)for j in (28,29)],
              points=int(p[28].size),same_after_flatten=np.array_equal(p[28].ravel(),p[29].ravel()))
    audits={}
    for r in refs['public_supplements']:
        data=get(work,r)
        ext=r['name'].split('.')[-1].lower()
        row={'kind':ext}
        if ext=='pdf':
            assert data.startswith(b'%PDF') and b'%%EOF' in data[-2048:]
        else:
            with ZipFile(BytesIO(data))as z:
                assert sum(f.file_size for f in z.infolist())<256*1024**2
                assert z.testzip() is None
                if ext=='docx':
                    root=ET.fromstring(z.read('word/document.xml'))
                    row['tables']=len(root.findall('.//{*}tbl'))
                elif ext=='xlsx':
                    row['worksheets']=len(ET.fromstring(z.read('xl/workbook.xml')).findall('.//{*}sheet'))
                else:
                    assert ext=='zip'
                    row['extensions']=sorted(set(Path(k).suffix.lower()for k in z.namelist()if not k.endswith('/')))
        audits[r['pmcid']]=row
    save('extras_checks',dict(ppg_pairs=results,workspace=shapes,supplements=audits))

if __name__=='__main__':
    main(Path(sys.argv[1]))

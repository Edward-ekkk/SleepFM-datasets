"""Read published numeric MAT arrays; keep ambiguous task indices unconverted.

250 Hz is the published release rate (paper DOI 10.1016/j.dib.2024.110406).
Clinical ECG was resampled by the authors. No timestamp or apnea truth is invented.
"""
from pathlib import PurePosixPath
import io, re, zipfile, xml.etree.ElementTree as ET
import numpy as np
from scipy.io import loadmat


def workbook_rows(raw):
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(io.BytesIO(raw)) as w:
        strings=[]
        if 'xl/sharedStrings.xml' in w.namelist():
            strings=[''.join(x.itertext()) for x in ET.fromstring(w.read('xl/sharedStrings.xml')).findall('s:si',ns)]
        rows=[]
        for row in ET.fromstring(w.read('xl/worksheets/sheet1.xml')).findall('.//s:row',ns):
            values={}
            for cell in row.findall('s:c',ns):
                v=cell.find('s:v',ns);text=v.text if v is not None else ''.join(cell.itertext())
                if cell.get('t')=='s':text=strings[int(text)]
                values[re.sub(r'\d','',cell.get('r'))]=text
            rows.append(values)
    header=rows[0]
    return [{header[k]:v for k,v in row.items() if k in header and header[k]} for row in rows[1:]]


def read_cardio_mat(archive,member):
    match=re.fullmatch(r'Cardiorespiratory DB/S_(\d+)/(Clinical/ECG12|Wearable/ECG1|Wearable/RESP)\.mat',member)
    if not match:raise ValueError('Expected an original whitelisted numeric MAT stream')
    variable=PurePosixPath(member).stem
    with zipfile.ZipFile(archive) as z:raw=z.read(member)
    mat=loadmat(io.BytesIO(raw),variable_names=[variable]);values=mat[variable]
    columns=12 if variable=='ECG12' else 1
    if values.ndim!=2 or values.shape[1]!=columns or values.dtype.kind not in 'fiu':
        raise ValueError('Unexpected numeric array geometry/type')
    return {'values':values,'subject':int(match[1]),'variable':variable,'sampling_hz':250.0,
            'time_seconds':np.arange(len(values))/250.0,'time_origin':'relative released-array origin; no wall clock',
            'synchronization':'author reports correlation-based synchronization; not independently re-estimated',
            'physical_units':'source numerical values retained; no further calibration inferred',
            'sleep_apnea_truth':None,'timebase_training_ready':False}


def read_cardio_task_metadata(archive,subject):
    with zipfile.ZipFile(archive) as z:rows=workbook_rows(z.read('DBInfo.xlsx'))
    matches=[r for r in rows if r.get('SUB')==str(int(subject))]
    if len(matches)!=1:raise ValueError('Missing or duplicate task metadata')
    return {'source_values':matches[0],'converted_intervals_seconds':None,
            'status':'HOLD_UNITS_AND_INDEX_ORIGIN',
            'reason':'Paper describes seconds, but released integers exceed recording duration; sample-index interpretation is only a hypothesis.',
            'sleep_apnea_truth':None}

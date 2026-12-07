"""Read original published belt arrays and task rows without executing workbook code."""
import io,re,zipfile,xml.etree.ElementTree as ET
import numpy as np

def read_three_belt(archive,member):
    if not re.fullmatch(r'Dataset updated/Raw Data/(Asymptomatic_Participants/A_P_\d+|Patient_Participants/P_P_\d+)\.xlsx',member):raise ValueError('Expected a whitelisted original participant workbook')
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(archive) as z:blob=z.read(member)
    with zipfile.ZipFile(io.BytesIO(blob)) as w:
        if w.testzip() is not None:raise ValueError('Workbook ZIP CRC mismatch')
        strings=[]
        if 'xl/sharedStrings.xml' in w.namelist():strings=[''.join(x.itertext()) for x in ET.fromstring(w.read('xl/sharedStrings.xml')).findall('s:si',ns)]
        raw=ET.fromstring(w.read('xl/worksheets/sheet1.xml')).findall('.//s:row',ns);rows=[];indexes=[]
        for row in raw:
            values={}
            for c in row.findall('s:c',ns):
                v=c.find('s:v',ns);text=v.text if v is not None else ''.join(c.itertext())
                if c.get('t')=='s':text=strings[int(text)]
                if c.find('s:f',ns) is not None:raise ValueError('Unexpected formula in raw data cells')
                values[re.sub(r'\d','',c.get('r'))]=text
            rows.append(values);indexes.append(int(row.get('r')))
    expected={'A':'ID','B':'PZT','C':'RIP','D':'Force','E':'Task','F':'Label'}
    # Explicitly inspected source typos, restricted to their original workbooks.
    if member.endswith('/A_P_52.xlsx'):expected['E']='Tasl'
    if member.endswith('/P_P_21.xlsx'):expected['F']='label'
    if rows[0]!=expected:raise ValueError(f'Unverified original column schema: {rows[0]}')
    signal=np.full((len(rows)-1,3),np.nan)
    for i,row in enumerate(rows[1:]):
        for j,col in enumerate(['B','C','D']):
            if row.get(col,'').strip():signal[i,j]=float(row[col])
    match=re.search(r'/(A|P)_P_(\d+)\.xlsx$',member);expected_id=match[1]+'P'+match[2];expected_group='0' if match[1]=='A' else '1'
    ids=[row.get('A') for row in rows[1:]];groups=[row.get('F') for row in rows[1:]]
    hold=set(ids)!={expected_id} or set(groups)!={expected_group}
    return {'signals':signal,'columns':['PZT','RIP','Force'],'original_column_headers':rows[0],'source_sheet_rows':np.array(indexes[1:]),'participant_ids':ids,'task_labels':[row.get('E') for row in rows[1:]],'group_labels':groups,'identity_or_group_issue_hold':hold,'filename_participant_key_unverified':expected_id,'author_nominal_sampling_hz':10.0,'nominal_seconds_from_sheet_rows':(np.array(indexes[1:])-2)/10.0,'measured_timestamps':None,'physical_units':'source numerical units not independently calibrated','apnea_event_truth':None,'timebase_training_ready':False}

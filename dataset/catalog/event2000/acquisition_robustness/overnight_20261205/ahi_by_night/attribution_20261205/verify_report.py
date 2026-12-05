"""Verify report counts and exported workbook caches against aggregate evidence."""
import hashlib
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np

HERE=Path(__file__).resolve().parent
M='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def load(name):return json.loads((HERE/name).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    assert sha(HERE/'protocol.json')=='4d8375760a7c6a9c10a1af6f22fe22b0b651d5035e97c3cf3b81d8a999a93616', 'Frozen protocol changed'
    data=load('report_inputs.json');by={r['id']:r for r in data['sources']}
    assert len(by)==len(data['sources'])
    for row in by.values():
        assert 0<=row['correct']<=row['valid']<=row['n'],row['id']
        assert row['coverage'] is None or 0<=row['coverage']<=1+1e-6,row['id']
        if row['confusion'] is not None:
            cm=np.asarray(row['confusion']); assert int(np.trace(cm[:,:4]))==row['correct'],row['id']
            assert int(cm[:,:4].sum())==row['valid'],row['id']
            den=cm.sum(axis=1);bal=float(np.mean(np.diag(cm[:,:4])[den>0]/den[den>0]))
            assert abs(bal-row['balanced'])<1e-10,row['id']
    for row in data['main']:
        assert by[row['auto']]['n']==by[row['manual']]['n']
    for row in data['oracles']:
        assert len({by[row[k]]['n'] for k in ['model','window','events']})==1
        assert len({by[row[k]]['coverage'] for k in ['model','window','events']})==1
    for row in data['reference_comparisons']:
        assert by[row['official']]['n']==by[row['raw']]['n']
    for row in data['sleep_comparisons']:
        assert row['known'] is not None, 'Missing matched-scope automatic control'
        assert len({by[row[k]]['n'] for k in ['auto','known','denominator','manual']})==1
    quality=load('quality_sensitivity/aggregate.json')
    assert quality['protocol_sha256']==sha(HERE/'protocol.json')
    assert quality['inference_identity']['policy_sha256']==sha(HERE/'protocol.json')
    assert quality['inference_identity']['script_sha256']==sha(HERE/'quality_inference.py')
    if quality['full_roster_complete']:
        q=quality['full_roster'];assert q['n']==249
        assert q['stages']['auto_all']['original']['correct']==168
        assert q['stages']['manual']['original']['correct']==164
        assert q['technical_checks']['common_respiratory_decisions_changed']==0
        assert q['technical_checks']['common_sleep_decisions_changed']==0
        assert q['coverage']['original']['observed_centers']==143095
        exported=load('quality_sensitivity/progress_summary.json')
        assert exported['is_complete_fixed_roster'] and exported['completed_nights']==249
        counts=exported['counts']
        assert q['coverage']['source_manual_sleep_seconds']==counts['source_manual_sleep_s']
        for label,prefix in [('original','frozen'),('alternative','alternative')]:
            assert q['coverage'][label]['observed_centers']==counts[prefix+'_windows']
            assert q['coverage'][label]['exact_manual_sleep_seconds']==counts[prefix+'_sleep_s']
    workbook=HERE/'AHI_ACC差距核查.xlsx'
    formula_count=0
    with ZipFile(workbook) as z:
        wb=ET.fromstring(z.read('xl/workbook.xml'))
        rel=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        refs={x.get('Id'):x.get('Target') for x in rel}
        sheets={x.get('name'):refs[x.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')] for x in wb.find(M+'sheets')}
        def xml_for(name):
            target=sheets[name]
            return ET.fromstring(z.read(target.lstrip('/') if target.startswith('/') else 'xl/'+target))
        root=xml_for('数值来源');cells={x.get('r'):x for x in root.iter(M+'c')}
        for i,row in enumerate(data['sources'],7):
            node=cells['H'+str(i)];assert node.find(M+'f') is not None
            assert math.isclose(float(node.findtext(M+'v')),row['correct']/row['n'],rel_tol=0,abs_tol=1e-12),row['id']
        links=root.find(M+'hyperlinks');assert links is not None and len(links)==len(data['sources'])
        for name in sheets:
            for node in xml_for(name).iter(M+'c'):
                assert node.get('t')!='e',(name,node.attrib)
                if node.find(M+'f') is not None:
                    formula_count+=1
                    assert node.find(M+'v') is not None,(name,node.get('r'))
    out=dict(status='pass',source_rows=len(by),main_rows=len(data['main']),
             same_scope_event_rows=len(data['oracles']),sleep_controls=len(data['sleep_comparisons']),
             reference_only_controls=len(data['reference_comparisons']),formula_cells=formula_count,
             quality_fixed_roster_complete=quality['full_roster_complete'],
             workbook_sha256=sha(workbook),inputs_sha256=sha(HERE/'report_inputs.json'))
    (HERE/'report_verification.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(out))

if __name__=='__main__':main()

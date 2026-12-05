"""Reconstruct same-night source event and stage rates from the original annotation clocks."""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import json
import re
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

HERE=Path(__file__).resolve().parent
ACQ=HERE.parents[1]/'dataset_acquisition_20261129'
SLEEP={'N1','N2','N3','N4','Rem','REM','Stage 1','Stage 2','Stage 3','Stage 4'}
AMBIGUOUS={'Movement','A'}
EVENTS={'Hypopnea','Hypopnoea','Central Apnea','Obstructive Apnea','Mixed Apnea'}


def stamp(s):
    return datetime.strptime(s,'%m/%d/%Y %I:%M:%S %p' if ' ' in s else '%m/%d/%Y')


def workbook():
    w=next((ACQ/'raw/respiration_insomnia').glob('*.xlsx'))
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(w) as z:
        strings=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        rows=ET.fromstring(z.read('xl/worksheets/sheet2.xml')).findall('.//s:row',ns)
    result={}
    for row in rows[1:]:
        cells={re.sub(r'\d','',e.attrib['r']):strings[int(v.text)] if e.attrib.get('t')=='s' else v.text for e in row for v in [e.find('s:v',ns)] if v is not None}
        sid=re.sub(r'(\d+)$',r'_\1',cells['A']).lower()
        result[sid]={k:float(cells[k]) if cells.get(k) not in ('',None) else None for k in ('AQ','BC','BE','BD','BF')}
    return result


def build():
    records=defaultdict(dict)
    for line in (ACQ/'qc/respiration_insomnia/decoded_labels.jsonl').open():
        row=json.loads(line)
        if row['kind'] in ('flow_events','stages'):
            records[row['subject_id']][row['kind']]=row
    book=workbook()
    assert set(records)==set(book) and len(book)==82
    audit={}
    for rid,rec in records.items():
        stages, events=rec['stages'],rec['flow_events']
        assert not events['parse_errors'] and not stages['parse_errors']
        delta=(stamp(events['start_time'])-stamp(stages['start_time'])).total_seconds()
        seq=stages['rows'];t0=seq[0]['onset_s'];times=np.asarray([r['onset_s'] for r in seq])
        assert set(r['label'] for r in seq)<=SLEEP|AMBIGUOUS|{'Wake'}
        contiguous=bool(np.all(np.diff(times)==30) and 0<=t0<30)
        reference_events=[e for e in events['rows'] if e['event_type'] in EVENTS]
        raw,seen=[],set()
        conflicts=outside=0
        for e in reference_events:
            key=(e['onset_s'],e['duration_s'])
            if key in seen:
                continue
            seen.add(key)
            index=int((e['onset_s']+delta-t0)//30)
            aligned=seq[index]['label'] if 0<=index<len(seq) else None
            claimed=e.get('event_stage')
            if aligned is None:
                outside+=1
            cls=lambda v: 'sleep' if v in SLEEP else 'wake' if v=='Wake' else 'unknown'
            if claimed and cls(claimed)!=cls(aligned):
                conflicts+=1
            raw.append((cls(claimed),cls(aligned)))
        # When the event carries its own sleep/wake annotation use that directly.
        # For rows without one, the original wall clock locates the matching hypnogram epoch.
        counts=Counter(claim if claim!='unknown' else at for claim,at in raw)
        tst=sum(r['label'] in SLEEP for r in seq)*30
        unknown=sum(r['label'] in AMBIGUOUS for r in seq)*30
        low=counts['sleep']*3600/(tst+unknown)
        high=(counts['sleep']+counts['unknown'])*3600/tst
        grades=[int(np.searchsorted([5,15,30],v,side='right')) for v in [low,high]]
        audit[rid]=dict(tst=tst,unknown_s=unknown,source_clock_delta_seconds=delta,stage_grid_contiguous=contiguous,
                        outside=outside,stage_disagreements=conflicts,n_events=len(raw),sleep=counts['sleep'],unknown=counts['unknown'],
                        lower=low,upper=high,stable_grade=grades[0] if grades[0]==grades[1] and contiguous and not outside else None,
                        book=book[rid])
    return audit


if __name__=='__main__':
    a=build()
    (HERE/'insomnia_reference.private.json').write_text(json.dumps(a), encoding='utf-8')
    print('stable',Counter(r['stable_grade'] for r in a.values()),'clocks',Counter(r['source_clock_delta_seconds'] for r in a.values()),'consistency',Counter((r['stage_grid_contiguous'],bool(r['outside']),bool(r['stage_disagreements'])) for r in a.values()))
    print([(k,r['tst']/3600,r['book'],r['n_events'],r['sleep'],r['stage_disagreements']) for k,r in list(a.items())[:5]])

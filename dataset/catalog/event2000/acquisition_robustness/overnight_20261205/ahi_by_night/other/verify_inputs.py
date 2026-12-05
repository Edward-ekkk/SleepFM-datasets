"""Re-open the source exports used for reference and compare two independent pressure pipelines."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import h5py
import numpy as np

HERE=Path(__file__).resolve().parent
ACQ=HERE.parents[1]/'dataset_acquisition_20261129'
sys.path.insert(0,str(ACQ/'scripts'))
from qc_respiration_insomnia import parse_label, txt, ident


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    ref=ACQ/'qc/respiration_insomnia/decoded_labels.jsonl'
    archives={x['file_name']:x['sha256'] for line in (ACQ/'catalog/core_respiration_insomnia.jsonl').open() for x in [json.loads(line)]}
    verified={}
    count=Counter()
    pressure={}
    for line in ref.open():
        row=json.loads(line)
        if row['kind'] not in ['stages','flow_events']:
            continue
        source=ACQ/'raw/respiration_insomnia'/row['source_archive']
        if source.name not in verified:
            verified[source.name]=digest(source)
            assert verified[source.name]==archives[source.name]
        read=parse_label(txt(source,row['source_member']),events=row['kind']=='flow_events')
        assert all(row[k]==v for k,v in read.items()) and ident(row['source_member'])==row['subject_id']
        count[row['kind']]+=1
    assert count=={'stages':82,'flow_events':82}
    # The historic 70 pressure HDFs used independent native conversion, QC,
    # joint normalization and valid-start generation. Compare all legal starts and
    # representative full contexts; do not use historical supervision or predictions.
    for p in sorted((ACQ/'processed/respiration_insomnia_32hz').glob('*.h5')):
        with h5py.File(p) as old,np.load(HERE/'private_pressure_inputs'/(p.stem+'.npz')) as new:
            starts=new['starts']
            assert np.array_equal(starts,old['context80s_project_strict_inference_start_seconds'][:])
            if not len(starts):
                pressure[p.stem]=0;continue
            x=new['x'];norm=json.loads(old.attrs['project_normalization_json'])
            assert json.loads(old.attrs['channels_json'])==['PressureFlow','Thorax','Abdom','SpO2']
            for s in starts[[0,len(starts)//2,-1]]:
                raw=old['signals'][:,s*32:(s+80)*32][[0,3,1,2]]
                expected=((raw.astype(np.float64)-np.asarray(norm['mean'])[:,None])/np.asarray(norm['std'])[:,None]).astype(np.float32)
                expected[1]=np.clip(raw[1].astype(np.float64)/100,0,1).astype(np.float32)
                np.testing.assert_allclose(x[:,s*32:(s+80)*32],expected,rtol=1e-5,atol=1e-6)
            pressure[p.stem]=min(3,len(starts))
    records=[json.loads(s) for s in (ACQ/'catalog/records_pediatric_psg9.jsonl').open()]
    for row in records:
        xdf=ACQ/row['source_xdf_relative_path']
        assert digest(xdf)==row['source_xdf']['sha256']
        root=ET.parse(xdf).getroot()
        for el in root.iter():
            el.tag=el.tag.rsplit('}',1)[-1]
        layers=[el for el in root.findall('.//Scorer') if el.findtext('ScorerID')==root.findtext('DefaultScorerID')]
        assert len(layers)==1
        expected=row['label_counts']
        for name in ['Apnea','Hypopnea']:
            assert len(layers[0].findall('.//'+name))==expected.get(name,0)
    out=dict(insomnia_checked_native_texts=dict(count),insomnia_label_archive_sha256=verified,
             independent_existing_pressure_HDFs_with_identical_QC_start_lists=len(pressure),
             independent_pressure_checks_on_first_middle_final_input=sum(pressure.values()),
             pediatric_source_hash_and_default_scorer_count_verified=len(records))
    (HERE/'verification.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()

"""Test fixed pilot labels against their adjusted-XML raster and raw annotations."""
from pathlib import Path
import ast
from collections import Counter
import hashlib
import json
import logging
import xml.etree.ElementTree as ET
import numpy as np
import h5py

HERE=Path(__file__).resolve().parent
REL=Path('/path/to/project/sah/timebase/runs/timebase_window_current_20261115/versions/7ccce9bf08a499c2')
CONVERTER=Path('/path/to/project/sah/src2/data_processing/edf_2_hdf5_continuous_adjusted.py')
GENERATOR=CONVERTER.with_name('generate_adjusted_respiratory_xml.py')

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def events(path):
    vals=[]
    for x in ET.fromstring(Path(path).read_bytes()).findall('.//ScoredEvent'):
        c=(x.findtext('EventConcept') or '').split('|')[0].strip().lower()
        if c not in {'hypopnea','obstructive apnea','central apnea','mixed apnea','apnea','unsure'}:continue
        vals.append((c,float(x.findtext('Start')),float(x.findtext('Duration'))))
    return vals

source=CONVERTER.read_text();namespace=dict(np=np,ET=ET,LOGGER=logging.getLogger('source_raster'))
needed={'event_concept_to_label','read_xml','event_sample_bounds','create_labels'}
nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in needed]
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(CONVERTER),'exec'),namespace)
frozen=json.loads((REL/'SOURCE_RELEASE.json').read_bytes())
manifest={r['record_id']:r for r in json.loads((REL/'data/MANIFEST.json').read_bytes())['rows']}
rows=[json.loads(x) for x in (HERE/'smoke/both_rows.jsonl').read_text().splitlines()]
details=[]
for r in rows:
    rid,c=r['record_id'],r['cohort'];prov=r['receipts']['label_provenance']['provenance']
    if c.startswith('shhs'):
        hdfpath=Path(manifest[rid]['source_hdf_signature']['path'])
        rawpath=Path('/path/to/project/data/shhs/polysomnography/annotations-events-nsrr')/c/(rid+'-nsrr.xml')
    else:
        hdfpath=Path(prov['sources']['HDF_signature']['path']);rawpath=Path(prov['sources']['NSRR_XML']['path'])
    adjusted=Path('/path/to/project/sah/data')/c/'xml_adjusted/xml_adjusted_aasm_3pct_or_arousal'/(rid+'-nsrr-adjusted.xml')
    q=dict(record_id=rid,cohort=c,adjusted_xml_exists=adjusted.is_file(),hdf_path=str(hdfpath),raw_xml_path=str(rawpath),adjusted_xml_path=str(adjusted))
    if adjusted.is_file():
        with h5py.File(hdfpath,'r') as h:
            labels=h['labels/sample_labels'][:]
            q['hdf_info_attrs']={k:(v.item() if isinstance(v,np.generic) else v) for k,v in h['info'].attrs.items()}
        reproduced=namespace['create_labels'](len(labels)+1800*32,namespace['read_xml'](adjusted),32)[900*32:-900*32]
        raw=events(rawpath);adj=events(adjusted);rawset=set(raw)
        rawAH={x for x in raw if x[0]!='unsure'};adjAH={x for x in adj if x[0]!='unsure'}
        raw_times={(s,d) for _,s,d in raw};raw_unsure={(s,d) for kind,s,d in raw if kind=='unsure'}
        raw_hyp={(s,d) for kind,s,d in raw if kind=='hypopnea'}
        adj_hyp={(s,d) for kind,s,d in adj if kind=='hypopnea'}
        q.update(sample_count=len(labels),hdf_label_sha256=hashlib.sha256(labels.tobytes()).hexdigest(),
                 reproduced_label_sha256=hashlib.sha256(reproduced.tobytes()).hexdigest(),
                 mismatch_samples=int((labels!=reproduced).sum()),binary_mismatch_samples=int(((labels>0)!=(reproduced>0)).sum()),
                 raw_named_AH=len(rawAH),adjusted_named_AH=len(adjAH),raw_unsure=len(raw_unsure),
                 raw_hypopnea_removed=len(raw_hyp-adj_hyp),unsure_converted_to_hypopnea=len((adj_hyp-raw_hyp)&raw_unsure),
                 added_hypopnea_without_same_time_raw_candidate=len((adj_hyp-raw_hyp)-raw_unsure),
                 adjusted_event_without_same_time_raw_candidate=sum((s,d) not in raw_times for _,s,d in adjAH),
                 raw_apnea_removed=sum(x not in adjAH for x in rawAH if x[0]!='hypopnea'),
                 raw_categories=dict(Counter(x[0] for x in raw)),adjusted_categories=dict(Counter(x[0] for x in adj)),
                 raw_xml_sha256=sha(rawpath),adjusted_xml_sha256=sha(adjusted))
    details.append(q)
    print(c,{k:v for k,v in q.items() if k in ['adjusted_xml_exists','mismatch_samples','binary_mismatch_samples','raw_named_AH','adjusted_named_AH','raw_hypopnea_removed','unsure_converted_to_hypopnea','added_hypopnea_without_same_time_raw_candidate','raw_apnea_removed']},flush=True)
public=dict(schema='adjusted_xml_label_audit_v1',sampling='First two frozen sorted records per cohort (SHHS1, SHHS2, MESA, MrOS1, MrOS2), fixed before examining results.',
            nights=len(details),with_adjusted_xml=sum(r['adjusted_xml_exists'] for r in details),
            converter_sha256=sha(CONVERTER),converter_frozen_source_sha256=frozen['external_sources'].get(str(CONVERTER)),
            generator_current_sha256=sha(GENERATOR),generator_historical_invocation_provenance='not established by this code read',
            exact_hdf_reproductions=sum(r.get('mismatch_samples')==0 for r in details),
            total_mismatch_samples=sum(r.get('mismatch_samples',0) for r in details),
            total_binary_mismatch_samples=sum(r.get('binary_mismatch_samples',0) for r in details),
            total_samples=sum(r.get('sample_count',0) for r in details),
            counts={k:sum(r.get(k,0) for r in details) for k in ['raw_named_AH','adjusted_named_AH','raw_hypopnea_removed','unsure_converted_to_hypopnea','added_hypopnea_without_same_time_raw_candidate','adjusted_event_without_same_time_raw_candidate','raw_apnea_removed']},
            by_cohort={c:{k:sum(r.get(k,0) for r in details if r['cohort']==c) for k in ['mismatch_samples','binary_mismatch_samples','raw_named_AH','adjusted_named_AH','raw_hypopnea_removed','unsure_converted_to_hypopnea','adjusted_event_without_same_time_raw_candidate']} for c in sorted({r['cohort'] for r in details})})
(HERE/'private/adjusted_label_audit.json').write_text(json.dumps(details,indent=2,default=str)+'\n')
(HERE/'adjusted_label_audit.json').write_text(json.dumps(public,indent=2)+'\n')
print(json.dumps(public),flush=True)

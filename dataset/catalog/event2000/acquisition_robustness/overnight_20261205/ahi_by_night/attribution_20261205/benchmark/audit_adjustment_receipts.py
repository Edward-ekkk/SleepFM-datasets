"""Check existing per-event adjustment receipts for the fixed ten pilot nights."""
import csv
import hashlib
import json
from collections import Counter,defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
rows=[json.loads(x) for x in (HERE/'smoke/both_rows.jsonl').read_text().splitlines()]
source=Path('/path/to/project/sah/data')
summaries={};details=[]
for cohort in sorted({r['cohort'] for r in rows}):
    picked={r['record_id'] for r in rows if r['cohort']==cohort}
    expected={};raw_expected={}
    for rid in picked:
        adj=source/cohort/'xml_adjusted/xml_adjusted_aasm_3pct_or_arousal'/(rid+'-nsrr-adjusted.xml')
        e=set()
        for n in ET.fromstring(adj.read_bytes()).findall('.//ScoredEvent'):
            if 'hypopnea' in (n.findtext('EventConcept') or '').lower():e.add((float(n.findtext('Start')),float(n.findtext('Duration'))))
        expected[rid]=e
    path=source/cohort/'xml_adjusted/xml_adjustment_audit.csv'
    counts=Counter();kept=defaultdict(set);receipt_rows=defaultdict(list)
    with path.open() as f:
        for r in csv.DictReader(f):
            if r['subject_id'] not in picked:continue
            rid=r['subject_id'];receipt_rows[rid].append(r)
            keep=r['keep_3pct']=='1';unsure=r['is_unsure']=='1'
            counts['candidate_rows']+=1;counts['kept' if keep else 'removed']+=1
            counts[('unsure_' if unsure else 'hypopnea_')+('kept' if keep else 'removed')]+=1
            counts['reason_'+r['reason_3pct']]+=1
            if r['spo2_drop'] and not keep and r['associated_arousal']=='0' and r['overlaps_nonwake']=='1':
                drop=float(r['spo2_drop'])
                if 2.99<=drop<3:counts['removed_drop_2p99_to_below_3_no_arousal']+=1
            if keep:kept[rid].add((float(r['start_sec']),float(r['duration_sec'])))
    mismatches={rid:len(kept[rid]^expected[rid]) for rid in picked}
    summaries[cohort]=dict(nights=len(picked),counts=dict(counts),receipt_vs_adjusted_hypopnea_mismatches=sum(mismatches.values()),
                           receipt_path=str(path),receipt_bytes=path.stat().st_size,
                           selected_receipt_rows_sha256=hashlib.sha256(json.dumps(receipt_rows,sort_keys=True).encode()).hexdigest())
    details.append(dict(cohort=cohort,rows=dict(receipt_rows),mismatches=mismatches))
out=dict(schema='historical_adjustment_receipts_fixed_sample_v1',sampling='Same first two frozen records per cohort as the predeclared ten-night label audit.',
         groups=summaries,total_hypopnea_membership_mismatches=sum(x['receipt_vs_adjusted_hypopnea_mismatches'] for x in summaries.values()),
         scope='Existing historical per-event decision receipts agree with current adjusted XML in sampled nights. Generator execution hash/time not recovered; no new clinical qualification performed.')
(HERE/'adjustment_receipt_audit.json').write_text(json.dumps(out,indent=2)+'\n')
(HERE/'private/adjustment_receipt_audit.json').write_text(json.dumps(details,indent=2)+'\n')
print(json.dumps(out),flush=True)

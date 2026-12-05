"""Check whether conditioning on known manual stages changes automatic counts."""
import json
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
rows=[]
for s in (HERE/'private/both_rows.jsonl').read_text().splitlines():
 try:rows.append(json.loads(s))
 except json.JSONDecodeError:continue
out=defaultdict(Counter)
for r in rows:
 c=out[r['cohort']];c['records']+=1
 c['input_windows']+=r['windows']['input'];c['stage_known_windows']+=r['windows']['manual_known']
 if r['windows']['input']!=r['windows']['manual_known']:c['nights_with_unknown_stage_windows']+=1
 if r['denominator_only'] is not None:
  recovered=r['denominator_only']*r['sleep_seconds']['manual']/3600
  assert abs(recovered-round(recovered))<1e-8
  if round(recovered)!=r['counts']['auto']:c['nights_auto_known_event_count_differs']+=1
 else:c['no_manual_sleep_denominator']+=1
result=dict(status='COMPLETE' if len(rows)==6337 else 'IN_PROGRESS',records=len(rows),groups={k:dict(v) for k,v in out.items()},
            interpretation='When every original input window has known manual stage, auto_all and auto_stage_known use identical interval/probability arrays. Otherwise denominator-only is conditional on the known-stage restriction and cannot be compared directly to unrestricted auto_all.')
(HERE/'stage_known_scope_audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result),flush=True)

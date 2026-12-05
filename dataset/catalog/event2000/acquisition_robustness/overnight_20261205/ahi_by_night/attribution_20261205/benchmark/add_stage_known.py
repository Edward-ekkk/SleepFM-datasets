"""Replay automatic predictions after restricting to known manual-stage windows."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
OLD=Path('/path/to/project/Baseline/baseline_reproduction/reviews/20261128_manual_sleep_eval_v2')
sys.path.insert(0,str(OLD));sys.path.insert(0,str(HERE.parent/'window_oracle'))
from manual_labels import _functions
from window_attribution import load_frozen_release
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=[json.loads(s) for s in (HERE/'private/both_rows.jsonl').read_text().splitlines()]
assert len(rows)==6337
decode,_,identity=load_frozen_release()
patch={};counts=Counter()
for r in rows:
 if r['windows']['input']==r['windows']['manual_known']:
  patch[r['record_id']]={'ahi':r['original_auto'],'count':r['counts']['auto'],'sleep_seconds':r['sleep_seconds']['auto'],'same_all_windows_known':True}
  continue
 pred=r['receipts']['predictions'];assert sha(pred['path'])==pred['sha256']
 with np.load(pred['path'],allow_pickle=False) as z:
  intervals=z['intervals'].copy();rp=z['respiratory_probability'].copy();sp=z['sleep_probability'].copy()
 prov=r['receipts']['label_provenance']['provenance']
 if r['split']=='dev':
  source=prov['sources']['window_targets'];assert sha(source['path'])==source['sha256']
  with np.load(source['path'],allow_pickle=False) as z:
   starts=z['input_starts'];ys=z['sleep']
   ix=np.searchsorted(starts,intervals[:,0]-40);assert np.array_equal(starts[ix],intervals[:,0]-40)
   known=ys[ix]>=0
 else:
  nsrr=prov['sources']['NSRR_XML'];prof=prov['sources']['Profusion_XML']
  assert sha(nsrr['path'])==nsrr['sha256'] and sha(prof['path'])==prof['sha256']
  stage=_functions()['sleep'](Path(nsrr['path']).read_bytes(),Path(prof['path']).read_bytes(),r['duration_seconds'])
  timeline=np.asarray(stage['timeline']);samples=timeline[intervals[:,0,None]+np.arange(10)]
  known=(samples>=0).all(axis=1)
 assert known.sum()==r['windows']['manual_known']
 point=decode(intervals[known],rp[known],sp[known],r['duration_seconds'],0.519871711730957)
 if r['denominator_only'] is not None:
  assert abs(point['predicted_event_count']*3600/r['sleep_seconds']['manual']-r['denominator_only'])<1e-10
 patch[r['record_id']]={'ahi':point['predicted_ahi'],'count':point['predicted_event_count'],'sleep_seconds':point['predicted_sleep_seconds'],
                        'same_all_windows_known':False,'known_mask_sha256':hashlib.sha256(known.tobytes()).hexdigest()}
 counts[r['cohort']]+=1
out=dict(status='COMPLETE',records=len(patch),replayed_unknown_stage_nights=dict(counts),decoder_identity=identity,
         source_rows_sha256=sha(HERE/'private/both_rows.jsonl'),script_sha256=sha(__file__),rows=patch)
(HERE/'private/stage_known_readouts.json').write_text(json.dumps(out)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='rows'}),flush=True)

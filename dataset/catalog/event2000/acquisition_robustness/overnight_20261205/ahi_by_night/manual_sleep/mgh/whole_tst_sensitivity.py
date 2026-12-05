"""Supplementary readout using the full native-stage TST with observed-only cluster counts."""
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from diagnostics import metrics


def main():
    rows=[json.loads(f.read_bytes()) for f in (HERE/'private_diagnostics').glob('*.json')]
    assert len(rows)==993
    for r in rows:
        full=r['full_sleep_s']; assert full>0 and r['reference'] is not None
        r['auto_clusters_full_tst']=r['auto_count']*3600/full if r['auto_all'] is not None else None
        r['manual_clusters_full_tst']=r['manual_count']*3600/full if r['manual'] is not None else None
    output={'scope':'Numerators use previous QC-valid 10-second centers only. Denominator uses all original manually staged sleep in the recording, including outside QC targets. This does not reconstruct unobserved respiratory episodes.',
            'registered':len(rows),'mean_full_tst_hours':float(np.mean([r['full_sleep_s'] for r in rows])/3600),
            'results':{k:metrics(rows,k) for k in ('auto_clusters_full_tst','manual_clusters_full_tst')}}
    (HERE/'whole_tst_sensitivity.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    for k,v in output['results'].items(): print(k,v['valid'],v['correct'],v['errors_per_hour']['mean_abs'])


if __name__=='__main__':main()

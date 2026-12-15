"""Independent 1-second sliding mask counts plus exact matches to the released window plans."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np

from read_native import DATASET, IDS, raw, metadata


PIN='d7e4c9406965a68c8039673c2e88a633c0a55d5f'
PREFIX='https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/'+PIN+'/'


def run(folder,report):
    entries=json.loads((DATASET/'partially_compatible/PSG_IPA/PAYLOADS.json').read_bytes())['files']
    rows=metadata()
    assert len({r['source_signal_sha256'] for r in rows.values()})==5
    assert len({tuple(t['native_digital_int32_sha256'] for t in r['channels']) for r in rows.values()})==5
    output=[]
    for rid in IDS:
        row=rows[rid]
        s=next(x for x in report['records'] if x['record_id']==rid)
        f=next(x for x in entries if x['path'].endswith('/'+row['plan_path']))
        assert f['sha256']==row['plan_sha256']
        payload=raw.fetch(PREFIX+f['path'],f['sha256'])
        assert len(payload)==f['bytes']
        masks=json.loads((folder/(rid+'.json')).read_bytes())
        manual=json.loads((folder/(rid+'_manual.json')).read_bytes())
        # Slice complete 80-second windows directly after trimming, without
        # using the published starts, strict_starts, or a cumulative sum.
        whole=np.asarray(masks['actual']).any(axis=0)[900:-900]
        direct=np.asarray(masks['direct']).any(axis=0)[900:-900]
        window=lambda v:np.lib.stride_tricks.sliding_window_view(v,80)[::10]
        keep=~window(whole).any(axis=1)
        earlier=~window(direct).any(axis=1)
        center_good=~window(whole)[:,40:50].any(axis=1)
        selected=np.flatnonzero(keep)*10+900
        refs={r['reference']:r['array_prefix'] for r in row['references']}
        audit=[]
        with np.load(BytesIO(payload),allow_pickle=False) as plan:
            assert np.array_equal(plan['input_starts_seconds'],selected)
            for r in manual:
                y=np.array(r['labels'],dtype='i1')
                z=plan[refs[r['reference']]+'respiratory_target']
                assert np.array_equal(z,y[keep]),(rid,r['reference'])
                audit.append(y)
        assert len(audit)==12
        y=np.stack(audit)
        pos=(y==1).all(axis=0)
        neg=(y==0).all(axis=0)
        known=(y!=-1).all(axis=0)
        for name,choose in [('unanimous_positive',pos),('unanimous_negative',neg),('mixed_votes',known&~pos&~neg),
                            ('supervised',known),('all_contexts',np.ones(len(keep),bool))]:
            g=s['window_counts'][name]
            expected=[choose,choose&keep,choose&~earlier,choose&earlier&~keep,
                      choose&~center_good,choose&center_good&~keep]
            assert [int(v.sum()) for v in expected]==[g[k] for k in ('count','clean','any_direct_violation','filter_only','center_affected','outside_center_only')]
        # The same positions are evaluated repeatedly by the 12 scorers.
        output.append(dict(record_id=rid,plan_url=PREFIX+f['path'],plan_sha256=f['sha256'],
             exact_start_count=len(selected),manual_arrays_compared=len(audit),
             matching_array_elements=int(len(selected)*len(audit)),mismatches=0,
             target_sha256_i1=sha256(y[:,keep].tobytes()).hexdigest(),
             accepted_start_sha256_i8=sha256(selected.astype('<i8').tobytes()).hexdigest(),
             scorer_order=[r['reference'] for r in manual],sliding_mask_check=True))
        print(rid,len(selected),len(audit),'match',flush=True)
    return dict(records=output,distinct_edf_hashes=5,distinct_ordered_native_channel_hash_sets=5,
                scope='Within these five recordings only. No assertion of subject independence or completed training deduplication.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('inputs',type=Path)
    cli.add_argument('report',type=Path)
    cli.add_argument('output',type=Path)
    opt=cli.parse_args()
    result=run(opt.inputs,json.loads(opt.report.read_bytes()))
    opt.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')

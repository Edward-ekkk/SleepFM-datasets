"""Extend the public ledger with complete, independently verified groups."""
import csv
from collections import Counter
from io import StringIO
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def text(path):
    return path.read_text(encoding="utf-8")


def calculate():
    if not __debug__:
        raise ValueError('Enable assertions')
    rows=list(csv.DictReader(text(HERE.parent/'round111/progress.csv').splitlines()))
    assert len(rows)==1108
    adds=json.loads(text(HERE/'checks.json'))
    seen=set()
    for addition in adds:
        report=addition['receipt']
        batch=addition['by_record']
        support=addition['gaps']
        j=batch['batch']
        assert j==17 and j not in seen
        seen.add(j)
        assert j==support['batch']
        assert report['complete_recovery_inventory_verified']
        assert report['result_files_independently_verified']==1630
        assert report['ordered_verified_result_sha256']==batch['chain']==support['ordered_digest']
        scope=report['coarse_and_pair_scope_counts']
        assert [a[0]for a in batch['results']]==list(range(64*j,min(1108,64*(j+1))))
        assert sum(a[1]for a in batch['results'])==scope['same_canonical_pairs_with_hits']
        assert sum(a[2]for a in batch['results'])==scope['distinct_canonical_pairs_with_hits']
        assert sum(a[3]for a in batch['results'])==scope['distinct_canonical_pairs_with_unresolved_positions']==len(support['pairs'])
        assert sum(a[3]>0 for a in batch['results'])==support['unique_queries']
        assert sum(r['original_lag_occurrences']for r in support['pairs'])==sum(n for k,n in report['alternate_native_shift_outcomes'].items()if k.startswith('UNRESOLVED'))
        for number,controls,alarm,gap in batch['results']:
            row=rows[number]
            assert row['review_state']=='awaiting_review' and int(row['batch'])==j
            assert int(row['public_ordinal'])==number and controls>0
            assert row['strict_admitted']=='0' and row['alternate_polarity_rechecked']=='0'
            state='alert_and_gap'if alarm and gap else 'alert'if alarm else 'gap'if gap else 'no_flag_in_original_pass'
            row.update(audited_public_views=1630,same_key_controls=controls,other_key_alert_pairs=alarm,
                       other_key_insufficient_pairs=gap,review_state=state,union_alert_pairs=alarm,
                       review_state_including_completed_checks=state)
    assert seen=={17}
    assert all(r['review_state']=='awaiting_review'for r in rows[1024:1088])
    assert all(r['dataset_id']=='isleeps_combined'for r in rows[1088:])
    assert sum(r['review_state']=='gap'for r in rows[1088:])==1
    assert rows[1100]['review_state']=='gap'
    assert len(support['pairs'])==1
    issue=support['pairs'][0]
    assert issue['reference']==['PSG_IPA','SN4_LimbMovements']
    assert issue['native_support']['reference_only_lacks_support']==issue['unique_lags']==865
    counts=Counter(r['review_state_including_completed_checks']for r in rows)
    out=StringIO()
    writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue(),dict(counts)


if __name__=='__main__':
    table,stats=calculate()
    assert table==text(HERE/'progress.csv')
    print(stats)

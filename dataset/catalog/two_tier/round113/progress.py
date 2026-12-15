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
    rows=list(csv.DictReader(text(HERE.parent/'round112/progress.csv').splitlines()))
    assert len(rows)==1108
    adds=json.loads(text(HERE/'checks.json'))
    seen=set()
    for addition in adds:
        report=addition['receipt']
        batch=addition['by_record']
        support=addition['gaps']
        j=batch['batch']
        assert j==16 and j not in seen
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
    assert seen=={16}
    assert sum(int(r["same_key_controls"])for r in rows)==1123
    assert sum(int(r["same_key_controls"])for r in rows if r["dataset_id"]=="PSG_AUDIO")==34
    assert all(r["review_state"]!="awaiting_review" for r in rows)
    assert rows[1039]["review_state"]==rows[1080]["review_state"]=="gap"
    assert rows[1079]["review_state"]=="alert"
    lags=json.loads(text(HERE/"alert16.json"))
    assert lags["receipt_chain"]==report["ordered_verified_result_sha256"]
    assert len(lags["pairs"])==1 and len(lags["pairs"][0]["anchors"])==4
    for a in lags["pairs"][0]["anchors"]:
        assert a["peak_index"]==1 and a["initial"][1]>=.95
        assert a["all_starts"]["strong_positions"]==0
        assert a["nonoverlap"]["review_positions"]==0
        assert max(a["nonoverlap"]["per_lead_max_abs"])<.221
    report=json.loads(text(HERE.parent/'round107/audit.json'))['reports']['2']
    check=json.loads(text(HERE/'polarity.json'))
    assert check['batch']==2 and check['completed'] and check['verified_so_far']==1630
    assert check['prior_chain']==report['ordered_verified_result_sha256']
    assert check['counts']['lags']==sum(report['alternate_native_shift_outcomes'].values())
    assert check['counts']['windows']==report['coarse_and_pair_scope_counts']['alternate_window_count']
    assert check['counts']['unresolved']==sum(n for k,n in report['alternate_native_shift_outcomes'].items() if k.startswith('UNRESOLVED'))
    assert check['counts']['negative_distinct_pairs']==0 and check['details']==[]
    for r in rows[128:192]:
        assert int(r['batch'])==2 and r['alternate_polarity_rechecked']=='0'
        assert r['negative_pairs']==r['incremental_pairs']==''
        r.update(alternate_polarity_rechecked=1,negative_pairs=0,incremental_pairs=0)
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

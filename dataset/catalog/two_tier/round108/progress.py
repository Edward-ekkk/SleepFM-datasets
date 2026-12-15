"""Join completed polarity checks onto the prior original-pass ledger."""
from collections import Counter
import csv
from io import StringIO
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent


def load(p):
    return json.loads(p.read_bytes())


def update():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    prior=HERE.parent/'round107'
    rows=list(csv.DictReader((prior/'progress.csv').read_text(encoding='utf8').splitlines()))
    reports=load(prior/'audit.json')['reports']
    assert len(rows)==1108
    checked=set()
    extra=Counter()
    seen=Counter()
    for batch in load(HERE/'polarity.json'):
        b=batch['batch']
        original=reports[str(b)]
        assert b not in checked and batch['completed']
        assert batch['verified_so_far']==(122 if b==0 else 1630)
        assert batch['prior_chain']==original['ordered_verified_result_sha256']
        assert batch['counts']['lags']==sum(original['alternate_native_shift_outcomes'].values())
        assert batch['counts']['negative_distinct_pairs']==len(batch['details'])
        checked.add(b)
        for pair in batch['details']:
            n=pair['public_ordinal']
            assert n//64==b and pair['query_source']==rows[n]['dataset_id']
            assert pair['anchors'] and all(a['confirmed'] for a in pair['anchors'])
            seen[n]+=1
            if not pair['already_flagged']:extra[n]+=1
    states=Counter()
    for i,row in enumerate(rows):
        assert i==int(row['public_ordinal'])
        completed=i//64 in checked
        row['alternate_polarity_rechecked']=int(completed)
        row['negative_pairs']=seen[i] if completed else ''
        row['incremental_pairs']=extra[i] if completed else ''
        state=row['review_state']
        if state=='awaiting_review':
            row['union_alert_pairs']=''
        else:
            a=int(row['other_key_alert_pairs'])+extra[i]
            row['union_alert_pairs']=a
            if a:state='alert_and_gap' if int(row['other_key_insufficient_pairs'])else 'alert'
        row['review_state_including_completed_checks']=state
        states[state]+=1
        assert row['strict_admitted']=='0'
    buf=StringIO()
    writer=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue(),dict(states)


if __name__=='__main__':
    data,summary=update()
    assert data==(HERE/'progress.csv').read_text(encoding='utf8')
    print(summary)

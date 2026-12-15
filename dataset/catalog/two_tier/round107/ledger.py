"""Build a non-admission progress ledger using public zero-based query ordinals."""
from collections import Counter
import csv
import io
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'round105'))
from reconcile_selection import verified,REGISTRY,stats


def load(path):
    return json.loads(path.read_bytes())


def generate(registry):
    if not __debug__:
        raise ValueError('Assertions must be enabled')
    history=HERE.parents[2]/'experiment_ready/training_ready_v2'
    assert stats(history,registry)==load(HERE.parent/'round105/selection.json')
    rows=sorted(map(json.loads,verified(registry,REGISTRY).splitlines()),key=lambda r:r['record_key'])
    keys=list(map(json.loads,(HERE.parent/'round058/records.jsonl').read_bytes().splitlines()))
    comparison=load(HERE/'audit.json')
    base=comparison['first_pass']
    assert base['total_queries']==len(rows)==len(keys)==1108
    assert base['exact_pairs']==1108 and base['distinct_key_exact_fingerprints']=={}
    assert all(v['queries_with_same_key_and_hash']==v['queries']for v in base['same_key_views_by_query_source'].values())
    data={}
    for p in comparison['by_record']:
        b=p['batch']
        stage=comparison['reports'][str(b)]
        assert p['chain']==stage['ordered_verified_result_sha256']
        assert [t[0]for t in p['results']]==list(range(b*64,min((b+1)*64,len(keys))))
        assert sum(t[2]for t in p['results'])==stage['coarse_and_pair_scope_counts']['distinct_canonical_pairs_with_hits']
        assert sum(t[3]for t in p['results'])==stage['coarse_and_pair_scope_counts']['distinct_canonical_pairs_with_unresolved_positions']
        assert sum(t[1]for t in p['results'])==stage['coarse_and_pair_scope_counts']['same_canonical_pairs_with_hits']+(0 if b else base['first_original']['same_key_hits'])
        for ordinal,self_hits,alerts,unresolved in p['results']:
            assert ordinal not in data
            data[ordinal]=(self_hits,alerts,unresolved)
    output=io.StringIO()
    metrics=['record_duration_seconds','unique_supervised_target_seconds','supervised_windows','positive_windows','signal_window_coverage','known_label_fraction']
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow(['public_ordinal','dataset_id','batch',*metrics,
        'equal_other_key_full_signals','audited_public_views','same_key_controls','other_key_alert_pairs',
        'other_key_insufficient_pairs','review_state','strict_admitted'])
    total=Counter()
    for i,(row,k) in enumerate(zip(rows,keys,strict=True)):
        assert row['record_key']==k['record_key'] and i==k['query_ordinal']
        assert row['quantitative_quality_pass'] and row['dataset_id']==k['dataset_id']
        if i not in data:
            n,ctrl,flag,gap=0,'','',''
            status='awaiting_review'
        else:
            ctrl,flag,gap=data[i]
            assert ctrl>=1
            n=1630
            status='alert_and_gap' if flag and gap else 'alert' if flag else 'gap' if gap else 'no_flag_in_original_pass'
        total[status]+=1
        writer.writerow([i,row['dataset_id'],i//64,*[row[t]for t in metrics],0,n,ctrl,flag,gap,status,0])
    return output.getvalue(),dict(total)


if __name__=='__main__':
    body,counts=generate(Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parents[2]/'experiment_ready/training_ready_v2/registry.jsonl')
    assert body==(HERE/'progress.csv').read_text(encoding='utf8')
    print(counts)

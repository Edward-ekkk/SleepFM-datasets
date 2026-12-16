"""Reconcile the known-record controls against the frozen ledger."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import csv

root=Path(__file__).resolve().parent


def rows(path):
    with (root/path).open(encoding='utf8')as f:
        return list(csv.DictReader(f))


def audit():
    if not __debug__:raise RuntimeError('Enable assertions')
    t=json.loads((root/'SUMMARY.json').read_text(encoding='utf8'))
    d=json.loads((root/'dryad.json').read_text(encoding='utf8'))
    for fn,check in t['hashes'].items():
        assert hashlib.sha256((root/fn).read_text(encoding='utf8').encode()).hexdigest()==check
    orig=rows('../round114/progress.csv')
    ctr=rows('pairs.csv')
    assert [int(i['pair_index'])for i in ctr]==list(range(1123))
    assert Counter(i['public_ordinal']for i in ctr)=={j['public_ordinal']:int(j['same_key_controls'])for j in orig}
    assert len(orig)==1108
    assert all(v['source']==orig[int(v['public_ordinal'])]['dataset_id']for v in ctr)
    assert Counter(v['source']for v in ctr)==t['real_positive_control']['by_source']
    assert all(v[k]=='6'for v in ctr for k in ('templates','in_bounds','fft_peak','direct_peak','resp_peak','two_resp_gt_0995','three_comparable'))
    assert all(v['strict_added']=='0'for v in ctr)
    assert sum(int(v['three_resp_ge_095'])for v in ctr)==6648
    assert all(v['source']=='PSG_AUDIO'or v['three_resp_ge_095']=='6' for v in ctr)
    assert len(d['queries'])==14 and sum(a['total']for a in d['queries'])==64
    assert all(a['status']==200 and a['total']==len(a['ids'])for a in d['queries'])
    assert {i for a in d['queries']for i in a['ids']}=={v['doi']for v in d['studies']}
    assert len(set(v['doi']for v in d['studies']))==48
    m=[v for v in d['studies']if 'manifest'in v]
    assert len(m)==21 and all(v['manifest']['status']==200 and sum(v['extensions'].values())==v['manifest']['total']for v in m)
    assert sum(v['manifest']['total']for v in m)==59
    assert sum(bool(v['matches'])for v in d['studies'])==18
    assert len(d['anonymous_readme_api_checks'])==2
    assert all(v['status']==401 and not v['verified']for v in d['anonymous_readme_api_checks'])
    assert t['current_strict_nights']==t['old_record_repairs']==t['new_source_cards']==0
    print('Verified all 1,123 positive pairs, 6,738 starts, 48 Dryad DOIs and 59 file entries.')


if __name__=='__main__':audit()

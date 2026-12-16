"""Verify aggregate results and synthetic controls without any participant files."""
import csv
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

here=Path(__file__).resolve().parent


def read(name):
    return json.loads((here/name).read_text(encoding='utf8'))


def rows(name):
    return [row for d in read(name)for row in d['rows']]


def checks():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    t=read('SUMMARY.json')
    for k,digest in t['source_hashes'].items():
        assert hashlib.sha256((here/k).read_text(encoding='utf8').encode()).hexdigest()==digest
    a=read('file_search.json')
    studies=read('studies.json')
    assert len({v['doi']for v in studies})==len(studies)==41
    assert len({r['host']for r in a['queries']})==88
    assert sum(r['received']for r in a['queries'])==sum(h['entries']for r in studies for h in r['index'].values())==3971
    assert all(s['record']['status']==200 and s['admitted']==0 for s in studies)
    for group in ['Biosignals','Sleep Annotations']:
        l=[s for s in studies if s['title'].startswith('SS')and group in s['title']]
        assert len(l)==5
        assert sum(r['record']['edf']for r in l)==(400 if group=='Biosignals'else 253)
        assert sum(r['record']['edf_restricted']for r in l)==(400 if group=='Biosignals'else 0)
    with (here/'control_counts.csv').open(encoding='utf8')as f:
        counts=list(csv.DictReader(f))
    assert [int(r['public_ordinal'])for r in counts]==list(range(1108))
    assert sum(r['chest_slot']!=''for r in counts)==1107
    assert all(int(r['different_integer'])==96 and r['admissions_changed']=='0'for r in counts)
    assert sum(int(r['oxygen_plus_thorax'])for r in counts)==99710
    assert sum(int(r['chest_plus_thorax']or 0)for r in counts)==99630
    c=read('control_totals.json')
    assert c['separate_counts_equal_after_direct_recalculation']
    assert sum(x['opportunities']for x in c['all']['separate'].values())==106368
    events=[v for i in rows('triggers.json')for v in i['triggers']]
    assert all(r['constant']==r['original']>0 and not r['direct']for r in events)
    assert len(events)==45 and sum(r['constant']for r in events)==53
    old=rows('../round114/overlaps.json')
    for name in ['triggers','support','real_pairs','exact']:
        rr=rows(name+'.json')
        assert len(rr)==len(old)==12
        assert all(all(a[k]==b[k]for k in ('ordinal','reference','source','positive','negative'))for a,b in zip(rr,old))
    pts=[p for r in rows('support.json')for p in r['points']]
    firing=[i for p in pts for i in p['details'][:3]if i['score']is not None and i['score']*p['sign']>=.95]
    assert len(firing)==48 and all(i['ref_changes_middle']==0 and i['inner_594']is None for i in firing)
    assert all(i['high_windows']<=1 for i in firing)
    for code,file in [('fft','real_pairs'),('direct','exact')]:
        totals=sum((Counter(x['counts']) for x in rows(file+'.json')),Counter())
        assert totals==Counter(t['supplementary_screen'][code])
        assert totals['native']+totals['fallback']==totals['integer']+totals['half_only']
        assert not totals['unsupported'] and not totals['strong']
    gaps=read('continuity.json')
    assert len(gaps)==56 and len({v['ordinal']for v in gaps})==46
    assert sum(v['stats']['surviving_original_lags']for v in gaps)==51162
    assert len({v['ordinal']for v in gaps+old})==53
    assert sum(t['states'].values())==1108 and t['current_strict_nights']==0
    return 'Verified search ledger, 1108 controls, 12 alert pairs, 56 continuity pairs and unchanged admission.'


if __name__=='__main__':
    print(checks())
    import stable,support
    spec=importlib.util.spec_from_file_location('engine',here/'../../../experiment_ready/remaining_v1/dedup_algorithm.py')
    engine=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    assert stable.test(engine) and support.test()
    print('Passed synthetic reversals, boundary, nonfinite and constant signals.')

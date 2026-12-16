"""Local consistency tests for public summaries, actual XLSX files and algorithms."""
from pathlib import Path
from hashlib import sha256
import csv
import json
import sys
from collections import Counter

here=Path(__file__).resolve().parent
ds=here.parents[2]
sys.path[:0]=[str(here),str(here.parent/'round106'),str(here.parent/'round115'),str(ds/'experiment_ready/remaining_v1')]
import alternate_polarity as native
import stable
import direct_scan
import review_lags
import dedup_algorithm as engine
from read_parameters import check

def load(name):
    return json.loads((here/name).read_text(encoding='utf-8-sig'))

def checks():
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    report=load('SUMMARY.json')
    x=load('delta.json')
    s=x['screen']
    assert report['strict_added']==report['current_strict_nights']==0 and not report['full_dedup_complete']
    assert sum(report['states'].values())==report['initially_qualified']==1108
    assert x['ordered_keys']==report['ordered_keys_digest']
    assert s['compared']+s['same_pairs']==report['reviewed_comparisons']==1108*1630
    assert s['direct']==s['shared']+s['additional_peaks']==50902699
    totals=sum((Counter(c)for c in x['per_source'].values()),Counter())
    assert all(totals[k]==v for k,v in s.items())
    assert all(totals['native_'+k]==v for k,v in x['results'].items())
    assert x['results']['native']+x['results']['fallback']==s['new_lags']==2795167
    assert not x['issues'] and 0<x['max_abs'][1]<=x['max_abs'][0]<.95
    with (here/'delta.csv').open(encoding='utf8')as f:
        data=list(csv.DictReader(f))
    assert [int(r['public_ordinal']) for r in data]==list(range(1108))
    assert sum(int(r['requested'])>0 for r in data)==x['targets_with_delta']==371
    for row in data:
        assert int(row['requested'])==int(row['native'])+int(row['fallback'])
        assert int(row['unresolved'])==int(row['review'])==int(row['strong'])==0
    for k,v in x['results'].items():assert sum(int(r[k])for r in data)==v
    for m,h in [(engine,x['engine']),(stable,x['stable']),(direct_scan,x['coarse_code']),
                (review_lags,x['source']['review']),(native,x['source']['native'])]:
        assert sha256(Path(m.__file__).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h
    p=load('parameters.json')
    for r in p['versions']:
        f=ds/'partially_compatible'/p['key']/'data'/('v%d.xlsx'%r['version'])
        assert f.stat().st_size==r['size'] and sha256(f.read_bytes()).hexdigest()==r['sha256']
        assert check(f)==r['tables']
    boa=load('boas.json')
    h=boa['headers']
    assert len({q['record']for q in h})==len(h)==49
    assert all(q['status']==206 and q['required_names'] and q['header_bytes']<=8192 for q in h)
    assert sum(q['four_nonconstant_scales']for q in h)==47
    assert all(q['channels']['PSG_SPO2']['physical_range']==[0.,0.] for q in h if not q['four_nonconstant_scales'])
    dual={q['record']for q in h if q['dual_scales']}
    previous=load('../round002/BOAS_selected20_dedup.json')['records']
    assert len(dual)==19 and dual=={q['record']for q in previous if q['calibrated_dual_airflow_quartet']}
    assert len({r['author_pid']for r in previous if r['record']in dual})==12
    assert len(load('radar.json')['materials'])==3
    a=load('search.json')
    assert a['summary']==report['search']
    assert sum(q['retrieved'] for q in a['pages'])==1084
    assert len(a['follow_up'])==34 and all(q['requests'][-1]['status']==200 for q in a['follow_up'])
    assert sum(len(q['requests'])>1 for q in a['follow_up'])==10
    assert native.controls()
    assert review_lags.controls(native)==x['control']
    test=direct_scan.test(engine,stable)
    assert test==dict(scalar_rows=2184,intervals=300)
    return dict(synthetic=test,public_positions=s['new_lags'],boas_headers=len(h),study_versions=len(p['versions']))

if __name__=='__main__':print(checks())

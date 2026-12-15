"""Compare only the remaining lag intervals in the registered public check."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse
import json
import sys
import numpy as np
from plan import read,build,HERE,PREV,WIDTH
from slices import digest,save
sys.path.insert(0,str(PREV))
from screen_public import ALGORITHM,load_ref,previous,screen
from alternate_probes import test

def check(fft,q,s,y,x,intervals):
    # Move the origin to the start of the slice. Add the query offset once,
    # so the translated lags are absolute reference start indices.
    checks=[dict(shift_range=[s+a,s+b],eligible_leads=[]) for a,b in intervals]
    r=test((q,s),dict(templates=[dict(start_seconds=0)]),[(None,None,y)],checks,x,fft)
    r.pop('query')
    r['remaining_intervals']=[[a-s,b-s] for a,b in r['remaining_intervals']]
    assert r['unique_shifts']==sum(b-a for a,b in intervals)
    return r

def controls(fft):
    gen=np.random.default_rng(92)
    template=gen.normal(size=(4,WIDTH)).astype('f4')
    rows=[]
    for s,lag in [(5930,-5631),(906,35)]:
        for scenario in ('two','one','none','one_valid'):
            t=s+lag
            x=gen.normal(size=(4,WIDTH+t+15)).astype('f4')
            if scenario!='none': x[0,t:t+WIDTH]=-3*template[0]+1
            if scenario=='two': x[3,t:t+WIDTH]=template[3]
            if scenario=='one_valid': x[2:,t+5]=np.nan
            result=check(fft,'control',s,template,x,[(lag-2,lag+4)])
            assert result['strong_shifts']==int(scenario=='two')
            assert result['candidate_shifts']==int(scenario in ('two','one'))
            assert result['remaining']==6*int(scenario=='one_valid')
            rows.append(dict(scenario=scenario,start=s,lag=lag,**result))
    return rows

def run(tmp,cache):
    assert __debug__
    plan=build()
    assert plan==json.loads((HERE/'plan.json').read_bytes())
    fields=['unique_shifts','supported','remaining','candidate_shifts','strong_shifts']
    data=json.loads((HERE/'slices.json').read_bytes())
    assert data['queries']==64
    checks={(r['query'],s['start']):s['signal_sha256'] for r in data['results'] for s in r['slices']}
    tasks=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for j in plan['jobs']:
        for site,rid,a,b in j['assignments']:
            tasks[site,rid][j['query']][j['start']].append([a,b])
    gaps={(r['query'],*r['reference']):r['remaining_intervals'] for r in read('alternate')['pairs'] if r['remaining']}
    refs={tuple(r['canonical_key']):r for r in read('references')}
    profiles={tuple(p['reference']):p for p in read('reference_support')['profiles']}
    fft=previous.batch.load_algorithm(ALGORITHM).ExactLagFFTCache(mode='full')
    tests=controls(fft)
    results=[]
    for key,query in sorted(tasks.items()):
        ref=refs[key]
        assert profiles[key]['source_sha256']==ref['source_sha256']
        x=load_ref(ref,cache)
        continuous=screen.merge(v for pair in screen.support(x) for v in pair)
        assert continuous==profiles[key]['usable_reference_start_intervals_32hz']
        for q,jobs in sorted(query.items()):
            original=gaps.pop((q,*key))
            assert screen.merge(t for g in jobs.values() for t in g)==screen.merge(original)
            parts=[]
            for s,intervals in sorted(jobs.items()):
                y=np.load(tmp/(q+'_'+str(s)+'.npy'),allow_pickle=False)
                assert y.shape==(4,WIDTH) and digest(y.tobytes())==checks[q,s]
                r=check(fft,q,s,y,x,intervals)
                parts.append(dict(start=s,**r))
            scores={k:sum(p[k] for p in parts) for k in fields}
            assert scores['unique_shifts']==sum(b-a for a,b in original)
            results.append(dict(query=q,reference=key,**scores,parts=parts))
        print(key[0],key[1],len(results),flush=True)
    assert len(results)==288 and len(gaps)==2
    for row in plan['held']:
        assert gaps[row['query'],*row['reference']]==row['no_reference_intervals']
    stats={}
    for cohort in sorted({k[0] for k in tasks}):
        rows=[r for r in results if r['reference'][0]==cohort]
        stats[cohort]=dict(pairs=len(rows),incomplete=sum(r['remaining']>0 for r in rows),
            peak=max(p['peak'] for r in rows for p in r['parts'] if p['peak'] is not None),
            **{k:sum(r[k] for r in rows) for k in fields})
    totals={k:sum(r[k] for r in results) for k in fields}
    assert totals['unique_shifts']==totals['supported']+totals['remaining']==503350
    other=sum(r['remaining'] for r in plan['held'])
    summary=dict(public_sources=stats,totals=totals,reference_files=len(tasks),
        held_reference_pairs=len(gaps),held_reference_shifts=other,
        all_remaining_shifts=totals['remaining']+other,
        all_remaining_pairs=len(gaps)+sum(r['remaining']>0 for r in results),
        max_direct_error=max(p['direct_error'] or 0 for r in results for p in r['parts']))
    print(summary,flush=True)
    save(HERE/'comparison.json',dict(**summary,controls=tests,pairs=results,held=plan['held']))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tmp',type=Path)
    parser.add_argument('--refs',type=Path)
    args=parser.parse_args()
    run(args.tmp,args.refs)

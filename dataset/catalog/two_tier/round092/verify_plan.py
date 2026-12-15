"""Independent enumeration of the previous gaps and direct checks of slice alignment."""
from collections import defaultdict
from pathlib import Path
from hashlib import sha256
import json
import argparse
import sys
import numpy as np
from plan import HERE,PREV,WIDTH,read
sys.path.insert(0,str(PREV))
from screen_public import screen,load_ref

def local(key):
    return json.loads((HERE/(key+'.json')).read_bytes())

def verify(tmp,cache):
    assert __debug__
    pairs=local('comparison')
    assigned=defaultdict(set)
    tests=defaultdict(list)
    reasons=0
    checks={(r['query'],v['start']):v['signal_sha256'] for r in local('slices')['results'] for v in r['slices']}
    for row in local('plan')['jobs']:
        q=row['query']
        for site,rid,a,b in row['assignments']:
            key=(q,site,rid)
            shifts=set(range(a,b))
            assert shifts and assigned[key].isdisjoint(shifts)
            assigned[key]|=shifts
            tests[site,rid].append((q,row['start'],a,b))
    assert len(assigned)==288
    for row in pairs['held']:
        key=(row['query'],*row['reference'])
        assert key not in assigned
        assigned[key]={x for a,b in row['no_reference_intervals'] for x in range(a,b)}
        reasons+=len(assigned[key])
    expected={(r['query'],*r['reference']):{x for a,b in r['remaining_intervals'] for x in range(a,b)}
              for r in read('alternate')['pairs'] if r['remaining']}
    assert assigned==expected and len(assigned)==290 and reasons==1570
    total=sum(map(len,assigned.values()))
    assert total==504920
    counts=0
    points=0
    pieces=0
    max_direct=0
    maxima={(r['query'],*r['reference'],part['start']):part['peak'] for r in pairs['pairs'] for part in r['parts']}
    refs={tuple(v['canonical_key']):v for v in read('references')}
    for key,rows in sorted(tests.items()):
        x=load_ref(refs[key],cache)
        for q,start,a,b in rows:
            y=np.load(tmp/(q+'_'+str(start)+'.npy'),allow_pickle=False)
            assert sha256(y.tobytes()).hexdigest()==checks[q,start]
            pieces+=1
            for lag in sorted({a,(a+b-1)//2,b-1}):
                at=start+lag
                assert at>=0 and at+WIDTH<=x.shape[1]
                active=[]
                for channel in (0,2,3):
                    u=x[channel,at:at+WIDTH].astype('f8')
                    v=y[channel].astype('f8')
                    if not (np.isfinite(u).all() and np.isfinite(v).all() and np.ptp(u)>0 and np.ptp(v)>0):continue
                    u-=u.mean()
                    v-=v.mean()
                    active.append(abs(float((u*v).sum()/np.sqrt((u*u).sum()*(v*v).sum()))))
                assert len(active)>=2 and max(active)<.95
                assert max(active)<=maxima[q,*key,start]+1e-6
                max_direct=max(max_direct,max(active))
                counts+=len(active)
                points+=1
    return dict(previous_unresolved_pairs=len(expected),previous_distinct_lags=total,allocated_once=total-reasons,
                held_without_support=reasons,assigned_intervals=pieces,direct_lags=points,direct_channel_checks=counts,
                max_direct_correlation=max_direct)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tmp',type=Path)
    parser.add_argument('--refs',type=Path)
    args=parser.parse_args()
    audit=verify(args.tmp,args.refs)
    print(audit)
    (HERE/'verification.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf8',newline='\n')

"""Allocate the remaining integer lags to a small set of possible query slices."""
from collections import defaultdict
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'round091'
WIDTH=600*32

def read(name):
    return json.loads((PREV/(name+'.json')).read_bytes())

def build():
    p=read('reference_support')
    spans={tuple(r['reference']):r['usable_reference_start_intervals_32hz'] for r in p['profiles']}
    gaps={(r['query'],*r['reference']):r['remaining_intervals'] for r in read('alternate')['pairs'] if r['remaining']}
    queries=defaultdict(list)
    held=[]
    for r in p['pairs']:
        q=r['query']
        k=tuple(r['reference'])
        segments=gaps[q,*k]
        assert sum(b-a for a,b in segments)==r['remaining']
        if r['needs_query_check']:
            assert r['reference_alone_impossible']==0
            queries[q].extend((k,a,b) for a,b in segments)
        else:
            assert r['reference_alone_impossible']==r['remaining']
            held.append(r)
    jobs=[]
    for row in read('inputs'):
        q=row['record_id']
        end=row['shape'][1]-WIDTH
        pending=queries[q]
        while pending:
            # The count of covered lags is piecewise linear in the integer start.
            # Test all its breakpoints. In a tie choose the point closest to the night centre.
            terms=[(a,b,l,h) for k,a,b in pending for l,h in spans[k]]
            candidates={0,end,end//2}|{v for a,b,l,h in terms for v in (l-a,l-b,h-a,h-b) if 0<=v<=end}
            def score(s):
                return sum(max(0,min(b,h-s)-max(a,l-s)) for a,b,l,h in terms)
            size,_,s=max((score(t),-abs(2*t-end),t) for t in candidates)
            assert size>0
            later=[]
            assignments=[]
            for k,a,b in pending:
                pos=a
                for l,h in spans[k]:
                    left,right=max(a,l-s),min(b,h-s)
                    if left>=right:
                        continue
                    assert pos<=left
                    if left>pos: later.append((k,pos,left))
                    assignments.append([*k,left,right])
                    pos=right
                if pos<b: later.append((k,pos,b))
            assert sum(y-x for _,_,x,y in assignments)==size
            jobs.append(dict(query=q,start=s,shifts=size,assignments=assignments))
            pending=later
    total=sum(j['shifts'] for j in jobs)
    assert total==503350 and len(held)==2 and len(queries)==64
    return dict(query_count=len(queries),range_count=len(jobs),planned_shifts=total,held=held,jobs=jobs)

if __name__=='__main__':
    result=build()
    (HERE/'plan.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(result['range_count'],result['planned_shifts'])

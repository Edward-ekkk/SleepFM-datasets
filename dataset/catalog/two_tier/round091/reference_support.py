"""Necessary condition: can the reference alone support any 600-s anchor at this lag?"""
from collections import defaultdict
from pathlib import Path
import argparse
import json
import numpy as np

from screen_public import load_ref,screen,inputs,HERE,WIDTH


def run(summary,cache):
    groups=defaultdict(list)
    lengths={r['record_id']:r['shape'][1] for r in inputs()}
    for row in summary['pairs']:
        if row['remaining']:
            groups[tuple(row['reference'])].append(row)
    refs=json.loads((HERE/'references.json').read_bytes())
    results=[]
    profiles=[]
    for ref in refs:
        key=tuple(ref['canonical_key'])
        if key not in groups:
            continue
        x=load_ref(ref,cache)
        # A reference start must have two fully finite, varying respiratory leads.
        allowed=screen.merge(pair for group in screen.support(x) for pair in group)
        profiles.append(dict(reference=list(key),source_sha256=ref["source_sha256"],
                             usable_reference_start_intervals_32hz=allowed))
        for r in groups[key]:
            q=r['query']
            # All possible starts of a length-WIDTH interval on the query are
            # allowed here. This is an upper bound, not actual comparison coverage.
            last=lengths[q]-WIDTH
            assert last>=0
            possible=screen.merge((a-last,b) for a,b in allowed)
            excluded=[]
            for a,b in r['remaining_intervals']:
                holes=screen.holes(a,b,possible)
                for lag in {a,b-1,(a+b)//2}:
                    exists=any(max(start,lag)<min(end,lag+last+1) for start,end in allowed)
                    assert exists!=any(l<=lag<h for l,h in holes)
                excluded.extend(holes)
            n=sum(b-a for a,b in excluded)
            assert 0<=n<=r['remaining']
            results.append(dict(query=q,reference=list(key),remaining=r['remaining'],
                reference_alone_impossible=n,needs_query_check=r['remaining']-n,
                no_reference_intervals=excluded))
    assert len(results)==summary['remaining_pairs']
    blocked=sum(t['reference_alone_impossible'] for t in results)
    open_queries=sorted({t['query'] for t in results if t['needs_query_check']})
    return dict(checked_pairs=len(results),reference_files=len(groups),
        shifts_without_any_reference_anchor=blocked,shifts_needing_query_check=summary['totals']['remaining']-blocked,
        queries_to_revisit=open_queries,count_queries_to_revisit=len(open_queries),
        pairs_requiring_query_check=sum(int(t['needs_query_check']>0) for t in results),
        scope="Necessary conditions for a 600-second continuous two-lead screen. Geometric feasibility is not a comparison or a negative match.",
        profiles=profiles,pairs=results)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('alternate',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--cache',type=Path)
    args=p.parse_args()
    data=run(json.loads(args.alternate.read_bytes()),args.cache)
    print({k:v for k,v in data.items() if k not in ('pairs','queries_to_revisit','profiles')})
    args.output.write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")

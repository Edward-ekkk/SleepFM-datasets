"""Compare the existing strict masks against reference labels before selection."""
import argparse
import json
from pathlib import Path

import numpy as np
from read_native import IDS, CHANNELS, metadata


def group(a, b):
    a=np.asarray(a, bool)
    return dict(all=int(a.sum()),retained=int((a & b).sum()),excluded=int((a & ~b).sum()))


def audit(folder,row):
    key=row['record_id']
    data=json.loads((folder/(key+'.json')).read_bytes())
    scores=json.loads((folder/(key+'_manual.json')).read_bytes())
    n=data['stats']['duration_seconds']
    assert key==data['stats']['record_id'] and n==row['duration_seconds']
    starts=np.arange(900,n-900-80+1,10)
    def windows(x,left=0,right=80):
        x=np.asarray(x,'i8')
        assert x.shape==(4,n) and x.min()>=0 and x.max()<=32
        c=np.c_[np.zeros(4,dtype='i8'),x.cumsum(axis=1)]
        return c[:,starts+right]-c[:,starts+left]
    d=windows(data['direct'])
    b=windows(data['actual'])
    center=windows(data['actual'],40,50)
    assert (b>=d).all() and np.array_equal(b[1:],d[1:])
    assert starts[0]==900 and starts[-1]+80<=n-900
    keep=~b.any(axis=0)
    before=~d.any(axis=0)
    only_filter=before & ~keep
    outside=~center.any(axis=0) & ~keep
    assert data['starts']==starts[keep].tolist()
    assert int(keep.sum())==row['strict_inference_windows']
    y=np.array([r['labels'] for r in scores],dtype='i1')
    assert y.shape==(12,len(starts)) and np.isin(y,[-1,0,1]).all()
    assert {r['reference'] for r in scores}=={'manual:'+str(i) for i in range(1,13)}
    assert len({r['known_hash'] for r in scores})==len({r['sleep_hash'] for r in scores})==1
    assert np.all((y>=0)==(y[0]>=0))
    known=y[0]>=0
    votes=(y==1).sum(axis=0)
    unanimous=known&(votes==12)
    refs={r['reference']:r for r in row['references']}
    raters=[]
    for item,t in zip(scores,y):
        registered=refs[item['reference']]
        folded=group(t==1,keep)
        negative=group(t==0,keep)
        assert [negative['retained'],folded['retained']]==registered['class_counts']
        assert int((keep&known).sum())==registered['supervised_windows']
        raters.append(dict(**{k:v for k,v in item.items() if k not in ('labels','sleep_hash','known_hash')},
                           positive=folded,negative=negative))
    codes=np.sum((b>0)*(1<<np.arange(4)[:,None]),axis=0)
    categories={'+'.join(channel for i,channel in enumerate(CHANNELS) if code&(1<<i)) or 'clean':int((codes==code).sum()) for code in range(16)}
    def reason(mask):
        return dict(count=int(mask.sum()),clean=int((mask&keep).sum()),
                    any_direct_violation=int((mask&~before).sum()),
                    filter_only=int((mask&only_filter).sum()),
                    center_affected=int((mask&~outside&~keep).sum()),
                    outside_center_only=int((mask&outside).sum()))
    ordered=[group(known & (votes==i),keep) for i in range(13)]
    assert sum(v['all'] for v in ordered)==known.sum()
    assert sum(v['retained'] for v in ordered)==(known&keep).sum()
    # These two agreement extremes are descriptive. No new consensus labels.
    groups={'all_contexts':reason(np.ones(len(starts),bool)),
            'supervised':reason(known),
            'unanimous_positive':reason(known&(votes==12)),
            'unanimous_negative':reason(known&(votes==0)),
            'mixed_votes':reason(known&(votes>0)&(votes<12))}
    for g in groups.values():
        assert g['clean']+g['any_direct_violation']+g['filter_only']==g['count']
        assert g['clean']+g['center_affected']+g['outside_center_only']==g['count']
    affected={}
    for i,channel in enumerate(CHANNELS):
        affected[channel]=dict(affected=int((b[i]>0).sum()),
            unanimous_positive_affected=int(((b[i]>0)&unanimous).sum()),
            unanimous_positive_sole_cause=int(((codes==1<<i)&unanimous).sum()),
            unanimous_positive_center_affected=int(((center[i]>0)&unanimous).sum()),
            sole_cause=int((codes==1<<i).sum()),direct=int((d[i]>0).sum()),
            seconds_with_native_issue=int(np.count_nonzero(data['direct'][i])),
            one_second_or_less_masked_bins=int(((b[i]>0)&(b[i]<=32)).sum()))
    coverage=float(keep.mean())
    fraction=float((known&keep).sum()/keep.sum())
    supervised=int((known&keep).sum())
    return dict(**data['stats'],window_counts=groups,channel_impacts=affected,
                mutually_exclusive_masks=categories,known_by_number_of_positive_manual_votes=ordered,
                per_scorer=raters,coverage=coverage,known_among_retained=fraction,
                supervised_seconds=supervised*10,
                original_quality_pass=bool(coverage>=.8 and fraction>=.8 and supervised>=1440),
                mask_changed=False)


def run(folder):
    rows=metadata()
    reports=[audit(folder,rows[k]) for k in IDS]
    def totals(field):
        return {k:{metric:sum(z[field][k][metric] for z in reports) for metric in fields}
                for k,fields in reports[0][field].items()}
    counts=totals('window_counts')
    affected=totals('channel_impacts')
    masks={k:sum(r['mutually_exclusive_masks'][k] for r in reports) for k in reports[0]['mutually_exclusive_masks']}
    assert sum(masks.values())==counts['all_contexts']['count']
    hist=[dict(all=sum(r['known_by_number_of_positive_manual_votes'][i]['all'] for r in reports),
               retained=sum(r['known_by_number_of_positive_manual_votes'][i]['retained'] for r in reports))
          for i in range(13)]
    return dict(recordings=len(reports),native_bytes=sum(z['bytes'] for z in reports),
                manual_annotation_files=sum(len(r['per_scorer']) for r in reports),
                manual_bytes=sum(v['bytes'] for z in reports for v in z['per_scorer']),
                counts=counts,affected_channels=affected,mutually_exclusive_masks=masks,
                vote_count_histogram=hist,original_quality_pass=sum(z['original_quality_pass'] for z in reports),
                aggregation='Sum across separate nights. Each time position counted once. Twelve manual scorers per night.',
                strict_added=0,records=reports)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('inputs',type=Path)
    cli.add_argument('output',type=Path)
    opt=cli.parse_args()
    result=run(opt.inputs)
    opt.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result['counts']))
    for z in result['records']:
        g=z['window_counts']
        print(z['record_id'],g['all_contexts']['count'],g['all_contexts']['clean'],g['supervised']['clean'],
              g['unanimous_positive']['count'],g['unanimous_positive']['clean'])

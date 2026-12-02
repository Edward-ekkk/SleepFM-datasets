"""Exercise accepted source records and fail-closed policy/domain selections."""
from pathlib import Path
from collections import Counter
import argparse,json,sys,time
import numpy as np

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--datasets',nargs='+',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--apsaa-roots',type=Path,nargs='*',default=[])
    p.add_argument('--record-keys',nargs='+',help='Exercise only this explicit subset; all active held records are still checked.')
    args=p.parse_args();root=args.root.resolve();sys.path.insert(0,str(root))
    from experiment_ready.training_ready_v2.reader import TrainingWindowDataset
    from experiment_ready.training_ready_v2.audit import sha
    folder=root/'experiment_ready/training_ready_v2'
    rows=[json.loads(l) for l in (folder/'registry.jsonl').read_text().splitlines()]
    held=[json.loads(l) for l in (folder/'held_records.jsonl').read_text().splitlines()]
    chosen=[r for r in rows if r['dataset_id'] in args.datasets];results=[]
    if args.record_keys:
        chosen=[r for r in chosen if r['record_key'] in args.record_keys]
        assert {r['record_key'] for r in chosen}==set(args.record_keys)
    assert chosen
    for r in chosen:
        kwargs=dict(dataset_id=r['dataset_id'],record_ids=[r['record_id']],domain=r['required_domain'],dataset_root=root,max_cached_records=1)
        if r['dataset_id']=='APSAA':
            found=[p for p in args.apsaa_roots if (p/r['source_plan_path']).exists() and sha(p/r['source_plan_path'])==r['source_plan_sha256']]
            assert found,'APSAA_PLAN_CACHE_NOT_FOUND';kwargs['payload_root']=found[0]
        ds=TrainingWindowDataset(**kwargs)
        assert len(ds)==r['supervised_windows'] and ds.class_counts==[r['negative_windows'],r['positive_windows']]
        indices={0,len(ds)//2,len(ds)-1}
        base,start,_=ds.segments[0]
        bk=int(np.searchsorted(base.offsets,start,side='right')-1)
        for target in (0,1):
            matches=np.flatnonzero(base.targets[bk]==target)
            if len(matches):indices.add(int(matches[0]))
        for index in sorted(indices):
            x,y=ds[index];meta=ds.metadata(index)
            assert x.shape==(4,2560) and x.dtype==np.float32 and np.isfinite(x).all()
            assert isinstance(y,np.int64) and int(y) in (0,1)
            assert meta['source_record_key']==r['record_key'] and meta['training_policy']==r['policy_id']
        results.append({'record_key':r['record_key'],'windows':len(ds),'class_counts':ds.class_counts,'windows_read':len(indices),'status':'PASS'})
        ds.close()
        if len(results)%50==0:print(json.dumps({'completed_records':len(results)}),flush=True)
    rejected=0
    for r in held:
        try:TrainingWindowDataset(dataset_id=r['dataset_id'],record_ids=[r['record_id']],domain=r['required_domain'],dataset_root=root)
        except ValueError as error:assert 'RECORD_NOT_TRAINING_READY_V2' in str(error);rejected+=1
        else:raise AssertionError('HELD_RECORD_ALLOWED')
    r=chosen[0]
    try:TrainingWindowDataset(dataset_id=r['dataset_id'],record_ids=[r['record_id']],domain='unspecified',dataset_root=root)
    except ValueError as error:assert 'EXPLICIT_MATCHING_DOMAIN_REQUIRED' in str(error)
    else:raise AssertionError('WRONG_DOMAIN_ALLOWED')
    result={'status':'PASS','scope':'All selected records constructed, exact class/window totals checked; first/middle/last and class examples read. Not an all-window reread or new model fit.',
      'accepted_records_exercised':len(results),'per_dataset':dict(Counter(r['record_key'].split(':')[0] for r in results)),
      'held_records_checked':len(held),'all_active_held_records_rejected':rejected==len(held),'wrong_domain_rejected':True,'reader_sha256':sha(folder/'reader.py'),
      'registry_sha256':sha(folder/'registry.jsonl'),'records':results}
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps({k:v for k,v in result.items() if k!='records'}),flush=True)

if __name__=='__main__':main()

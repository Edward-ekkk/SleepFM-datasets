"""Freeze and screen consecutive candidate batches without double allocation.

Run one queue process per cohort/output-prefix. Existing immutable batch files
are authoritative claims, so late-arriving earlier filenames cannot shift a
numeric offset and silently allocate the same source night twice.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,json,shutil,sys,time
import screen_event2000_batch as screen
import screen_event2000_public_all_cohorts as public


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['candidates','reference-code','baseline-cache','previous','output-parent','selection-parent']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--prefix',default='physionet_batch');p.add_argument('--workers',type=int,default=16)
    p.add_argument('--limit',type=int,default=100);p.add_argument('--expected-records',type=int,default=994)
    p.add_argument('--extra-candidates',type=Path,action='append',default=[])
    p.add_argument('--required-admissions',type=Path,required=True)
    p.add_argument('--watch',action='store_true');a=p.parse_args()
    assert 1<=a.workers<=24 and 1<=a.limit<=200
    assert a.prefix.replace('_','').isalnum()
    assert 'experiment_ready' not in a.output_parent.resolve().parts
    sys.path.insert(0,str(a.reference_code/'dataset'))
    from experiment_ready.remaining_v1 import dedup_algorithm
    screen.algo=dedup_algorithm
    while True:
        version=json.loads((a.candidates/'build_code_proof.json').read_text());claimed=set();numbers=[]
        for batch in a.output_parent.glob(a.prefix+'*/batch.json'):
            value=json.loads(batch.read_text());numbers.append(int(batch.parent.name[len(a.prefix):]))
            for record in value['records']:
                key=(record['dataset_id'],record['record_id']);assert key not in claimed,'DUPLICATE_IMMUTABLE_BATCH_ALLOCATION'
                claimed.add(key)
        available=[]
        for p in sorted((a.candidates/'record_receipts').glob('*.json')):
            receipt=json.loads(p.read_text())
            if receipt['status']!='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' or receipt.get('build_code_proof')!=version:continue
            r=receipt['record']
            if (r['dataset_id'],r['record_id']) not in claimed:available.append(p)
        summary_path=a.candidates/'build_summary.json'
        summary=json.loads(summary_path.read_text()) if summary_path.exists() else {}
        progress_path=a.candidates/'build_progress.json'
        if progress_path.exists():
            progress=json.loads(progress_path.read_text())
            if progress.get('status')=='COMPLETE_CANDIDATES_NOT_ADMITTED':summary=progress
        # A retained pilot summary must never close a larger incremental run.
        complete=(summary.get('selected')==a.expected_records and summary.get('processed')==a.expected_records
                  and summary.get('missing',0)==0
                  and len(list((a.candidates/'record_receipts').glob('*.json')))==a.expected_records)
        if len(available)<a.limit and not complete:
            if not a.watch:break
            time.sleep(20);continue
        if not available:break
        chosen=available[:a.limit];number=max(numbers,default=-1)+1
        name=a.prefix+f'{number:03}';selection=a.selection_parent/name;out=a.output_parent/name
        assert not selection.exists() and not out.exists(),'IMMUTABLE_DESTINATION_ALREADY_EXISTS'
        (selection/'record_receipts').mkdir(parents=True)
        shutil.copyfile(a.candidates/'build_code_proof.json',selection/'build_code_proof.json')
        for p in chosen:shutil.copyfile(p,selection/'record_receipts'/p.name)
        args=SimpleNamespace(output=out,reference_code=a.reference_code,candidates=selection,baseline_cache=a.baseline_cache,
          offset=0,limit=len(chosen),workers=a.workers,previous=a.previous,
          extra_candidates=a.extra_candidates,required_admissions=a.required_admissions)
        print('FREEZE',name,len(chosen),'WORKERS',a.workers,flush=True)
        screen.prepare(args)
        screen.dump(out/'queue_execution.json',{'script_sha256':screen.sha(Path(__file__)),
          'shared_screen_script_sha256':screen.sha(Path(screen.__file__)),'workers':a.workers,
          'selection_from_unclaimed_canonical_records':True,'source_candidates':str(a.candidates)})
        screen.controls(args);screen.baseline(args)
        assert json.loads((out/'baseline_progress.json').read_text())['status']=='COMPLETE'
        # Previous-public source set must be fully verified before any cross screen.
        assert json.loads((a.previous/'verified.json').read_text())['status']=='ALL305_PAYLOADS_VERIFIED'
        args.candidates=a.candidates;args.workers=min(4,a.workers)
        public.prepare(args);public.run(args)
        assert json.loads((out/'public_progress.json').read_text())['status']=='COMPLETE'
        print('SCREEN_PHASES_COMPLETE_REVIEW_REQUIRED',name,flush=True)


if __name__=='__main__':main()

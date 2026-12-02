"""Complete signal-only screens against an immutable public comparison set.

Runs alongside the private MESA/MrOS screen, using its identical frozen query
templates and reviewed arithmetic. No source labels are read. This is bounded
waveform matching, not proof of different people or arbitrary time-warp absence.
"""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
import argparse,concurrent.futures,json,time
import numpy as np
import screen_event2000_batch as screen


def prepare(a):
    dest=a.output/'public_targets.json'
    assert not dest.exists(),'IMMUTABLE_PUBLIC_TARGET_SET_ALREADY_EXISTS'
    prior=json.loads((a.previous/'manifest.json').read_text());assert len(prior['records'])==305 and prior['labels_read'] is False
    targets=[]
    for r in prior['records']:
        path=(a.previous/r['comparison_path']).resolve();assert path.is_relative_to(a.previous.resolve())
        assert screen.sha(path)==r['comparison_sha256']
        targets.append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'path':str(path),'sha256':r['comparison_sha256'],
          'format':'npz','cohort':'previous_public','source_published_sha256':r['source_signal_sha256'],'clock_offset_seconds':r['clock_offset_seconds']})
    version=json.loads((a.candidates/'build_code_proof.json').read_text())
    for p in sorted((a.candidates/'record_receipts').glob('*.json')):
        receipt=json.loads(p.read_text())
        if receipt['status']!='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' or receipt['build_code_proof']!=version:continue
        r=receipt['record'];path=Path(r['native_cache_path']);assert screen.sha(path)==r['native_cache_sha256']
        targets.append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'path':str(path),'sha256':r['native_cache_sha256'],
          'format':'npy','cohort':'new_candidates','receipt_path':str(p),'receipt_sha256':screen.sha(p),'clock_offset_seconds':0})
    ids=[(r['dataset_id'],r['record_id']) for r in targets];assert len(ids)==len(set(ids))
    batch=json.loads((a.output/'batch.json').read_text())
    assert {(r['dataset_id'],r['record_id']) for r in batch['records']}<=set(ids)
    screen.dump(dest,{'records':targets,'batch_sha256':screen.sha(a.output/'batch.json'),
      'previous_manifest_sha256':screen.sha(a.previous/'manifest.json'),'candidate_code_proof':version,
      'labels_read':False,'script_sha256':screen.sha(Path(__file__))})
    print('PUBLIC_TARGETS_PREPARED',len(targets),flush=True)


def one(item):
    ordinal,r,output=item;start=time.time();path=Path(r['path']);assert screen.sha(path)==r['sha256'],'PUBLIC_COMPARISON_PAYLOAD_CHANGED'
    if r['format']=='npz':
        with np.load(path,allow_pickle=False) as z:
            assert set(z.files)=={'x','signal_valid_1s'},'LABEL_FREE_COMPARISON_REQUIRED'
            x=z['x'];valid=z['signal_valid_1s']
            assert len(valid)*32==x.shape[1]
    else:x=np.load(path,allow_pickle=False,mmap_mode='r')
    assert x.shape[0]==4 and x.dtype==np.float32
    _,features=screen.algo.signal_features(x)
    if features.shape[1]>=600:
        peaks=screen.coarse_peaks(features)
        checked,hits=screen.verify_peaks(x,peaks,skip=(r['dataset_id'],r['record_id']),clock_offset=r['clock_offset_seconds'])
    else:peaks=[];checked=0;hits=[]
    result={'ordinal':ordinal,'dataset_id':r['dataset_id'],'record_id':r['record_id'],'cohort':r['cohort'],
      'status':'SCREEN_COMPLETE' if features.shape[1]>=600 else 'HOLD_TOO_SHORT_FOR_FIXED_TEMPLATES',
      'payload_sha256':r['sha256'],'query_templates':len(screen.Q),'coarse_peaks':len(peaks),'native_peaks_checked':checked,
      'self_match_excluded':True,'candidates':hits,'all_peak_cap':None,'elapsed_seconds':time.time()-start}
    screen.dump(output/'public_results'/f'{ordinal:05}.json',result);return result


def run(a):
    plan=json.loads((a.output/'public_targets.json').read_text());assert plan['batch_sha256']==screen.sha(a.output/'batch.json')
    control=json.loads((a.output/'controls.json').read_text());assert control['status']=='PASS' and control['batch_sha256']==plan['batch_sha256']
    tasks=[(i,r,a.output) for i,r in enumerate(plan['records']) if not (a.output/'public_results'/f'{i:05}.json').exists()]
    total=len(plan['records']);done=total-len(tasks);errors=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers,initializer=screen.initialize,initargs=(a.output,a.reference_code)) as pool:
        jobs={pool.submit(one,item):item[0] for item in tasks}
        for f in concurrent.futures.as_completed(jobs):
            try:f.result();done+=1
            except Exception as e:errors.append({'ordinal':jobs[f],'error':type(e).__name__+': '+str(e)})
            if (done+len(errors))%25==0:
                screen.dump(a.output/'public_progress.json',{'status':'RUNNING','complete':done,'expected':total,'errors':errors})
                print('PUBLIC_SCREENED',done,'ERRORS',len(errors),flush=True)
    screen.dump(a.output/'public_progress.json',{'status':'COMPLETE' if done==total and not errors else 'INCOMPLETE',
      'complete':done,'expected':total,'errors':errors,'public_targets_sha256':screen.sha(a.output/'public_targets.json'),
      'batch_sha256':plan['batch_sha256'],'script_sha256':screen.sha(Path(__file__)),
      'shared_screen_script_sha256':screen.sha(Path(screen.__file__))})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['prepare','run'])
    for key in ['output','reference-code','previous','candidates']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--workers',type=int,default=2);a=p.parse_args();assert 1<=a.workers<=4
    assert 'experiment_ready' not in a.output.resolve().parts
    {'prepare':prepare,'run':run}[a.phase](a)


if __name__=='__main__':main()

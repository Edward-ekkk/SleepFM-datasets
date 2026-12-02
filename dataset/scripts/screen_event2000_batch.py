"""Signal-only duplicate screening for an immutable candidate batch.

Uses the already published algorithm: three temporal regions, two coarse
features, every coarse local maximum, then every native32Hz lag. No hit cap.
The 5,542-record MESA/MrOS cache and all resulting identifiers stay private.
This script alone does not admit records: previous-public and within-new
comparisons, candidate review, reader gates and publication remain required.
"""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,sys,time
import numpy as np


def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()


def dump(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.pending')
    tmp.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n');tmp.replace(p)


def prepare(a):
    assert not (a.output/'batch.json').exists(),'IMMUTABLE_BATCH_ALREADY_PREPARED'
    version=json.loads((a.candidates/'build_code_proof.json').read_text());receipts=[]
    for p in sorted((a.candidates/'record_receipts').glob('*.json')):
        v=json.loads(p.read_text())
        if v['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' and v['build_code_proof']==version:receipts.append((p,v))
    chosen=receipts[a.offset:a.offset+a.limit];assert len(chosen)==a.limit,'WAIT_FOR_COMPLETE_CANDIDATE_BATCH'
    records=[];queries=[];signals=[];templates=[]
    for p,v in chosen:
        r=v['record'];assert sha(r['native_cache_path'])==r['native_cache_sha256']
        x=np.load(r['native_cache_path'],allow_pickle=False);_,feat=algo.signal_features(x);total=feat.shape[1];ids=[]
        for kind in [0,1]:
            possible=np.arange(900,total-1500+1,60,dtype=int)
            for region,group in enumerate(np.array_split(possible,3)):
                stats=[]
                for start in group:
                    part=feat[kind,start:start+600];c=algo.coarse(part);sd=float(np.std(c,dtype=np.float64))
                    physiologic=True if kind else np.mean((part>=50)&(part<=100))>=.99
                    varied=sd>1e-10 and np.count_nonzero(np.abs(np.diff(c))>.05*sd)>=12
                    stats.append(float(np.std(part,dtype=np.float64)) if np.isfinite(part).all() and physiologic and varied else -1)
                if not len(group) or max(stats)<=1e-10:continue
                start=int(group[int(np.argmax(stats))]);c=algo.coarse(feat[kind,start:start+600]);c-=c.mean();norm=np.linalg.norm(c)
                if norm<=1e-10:continue
                q=len(queries);ids.append(q);queries.append({'template_id':q,'record_index':len(records),'kind':kind,'region':region,'start_seconds':start})
                templates.append((c/norm).astype(np.float32));signals.append(x[:,start*32:(start+600)*32])
        records.append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'native_cache_path':r['native_cache_path'],
          'native_cache_sha256':r['native_cache_sha256'],'receipt_path':str(p),'receipt_sha256':sha(p),
          'template_ids':ids,'distinct_template_starts':len({queries[q]['start_seconds'] for q in ids}),
          'full_trimmed_channel_sha256':r['trimmed_channel_sha256']})
    assert signals,'NO_VARIABLE_SIGNAL_TEMPLATES'
    a.output.mkdir(parents=True,exist_ok=True);np.save(a.output/'templates_signal32.npy',np.stack(signals),allow_pickle=False)
    np.savez_compressed(a.output/'templates_coarse.npz',templates=np.stack(templates))
    dump(a.output/'batch.json',{'records':records,'queries':queries,'candidate_code_proof':version,
      'signal_templates_sha256':sha(a.output/'templates_signal32.npy'),'coarse_templates_sha256':sha(a.output/'templates_coarse.npz'),
      'algorithm_sha256':sha(Path(algo.__file__)),'all_peak_cap':None,'labels_used_for_templates':False})
    print('PREPARED',len(records),'RECORDS',len(queries),'TEMPLATES',flush=True)


def initialize(output,reference):
    global algo,BATCH,Q,SIGNALS,GROUPS,GROUP_IDS,CACHE
    sys.path.insert(0,str(reference/'dataset'))
    from experiment_ready.remaining_v1 import dedup_algorithm as algo
    BATCH=json.loads((output/'batch.json').read_text());Q=BATCH['queries']
    assert sha(Path(algo.__file__))==BATCH['algorithm_sha256']
    assert sha(output/'templates_signal32.npy')==BATCH['signal_templates_sha256']
    assert sha(output/'templates_coarse.npz')==BATCH['coarse_templates_sha256']
    SIGNALS=np.load(output/'templates_signal32.npy',allow_pickle=False,mmap_mode='r')
    with np.load(output/'templates_coarse.npz',allow_pickle=False) as z:templates=z['templates']
    GROUP_IDS=[[q['template_id'] for q in Q if q['kind']==kind] for kind in [0,1]]
    GROUPS=[templates[ids] for ids in GROUP_IDS];algo.FFT_CACHE.clear();CACHE=algo.ExactLagFFTCache(mode='full')


def coarse_peaks(features):
    c=algo.coarse(features);found=[]
    for kind in [0,1]:
        if not len(GROUP_IDS[kind]):continue
        _,peaks,truncated=algo.all_peaks(c[kind],GROUPS[kind],kind);assert not truncated
        found.extend((GROUP_IDS[kind][q],at,score) for q,at,score in peaks)
    return found


def verify_peaks(x,peaks,skip=None,clock_offset=0):
    candidates=[];checked=0
    for q,at,score in peaks:
        owner=BATCH['records'][Q[q]['record_index']]
        if skip==(owner['dataset_id'],owner['record_id']):continue
        lo=max(0,at-12)*32;hi=min(x.shape[1],(at+612)*32)
        if hi-lo<19200:continue
        curves=CACHE.curves(x[:,lo:hi],SIGNALS[q],template_key=q);checked+=1
        maximum=float(curves.max());agreement=np.sort(curves,axis=0)[-2];best=int(agreement.argmax());two=float(agreement[best])
        if maximum>=.95:
            candidates.append({'template_id':q,'record_index':Q[q]['record_index'],'coarse_correlation':score,
              'target_original_clock_seconds':clock_offset+(lo+best)/32,'query_original_clock_seconds':Q[q]['start_seconds'],
              'maximum_resp_correlations':curves.max(axis=1).tolist(),'shared_lag_resp_correlations':curves[:,best].tolist(),
              'shared_lag_second_correlation':two,'strong_candidate':two>.995,'requires_review':True})
    return checked,candidates


def baseline_one(item):
    path,output=item;start=time.time();r=json.loads(path.read_text());assert r['status']=='PRIVATE_CACHE_VERIFIED'
    assert sha(r['features_path'])==r['features_sha256']
    with np.load(r['features_path'],allow_pickle=False) as z:peaks=coarse_peaks(z['features_1Hz'])
    checked=0;candidates=[]
    if peaks:
        assert sha(r['signal_path'])==r['signal_sha256'],'PRIVATE_BASELINE_CACHE_CHANGED'
        x=np.load(r['signal_path'],allow_pickle=False,mmap_mode='r');checked,candidates=verify_peaks(x,peaks,clock_offset=900)
    result={'ordinal':r['ordinal'],'record_id':r['record_id'],'cohort':r['cohort'],'status':'SCREEN_COMPLETE',
      'private_cache_receipt_sha256':sha(path),'query_templates':len(Q),'coarse_peaks':len(peaks),'native_peaks_checked':checked,
      'candidates':candidates,'all_peak_cap':None,'elapsed_seconds':time.time()-start}
    dump(output/'baseline_results'/f"{r['ordinal']:05}.json",result);return result


def controls(a):
    initialize(a.output,a.reference_code);proof=[]
    for index in sorted({0,len(BATCH['records'])//2,len(BATCH['records'])-1}):
        r=BATCH['records'][index];x=np.load(r['native_cache_path'],allow_pickle=False)
        for shift,gain,offset in [(0,1,0),(37.375,-2.37,500)]:
            pad=int(shift*32);y=np.concatenate([np.repeat(x[:,:1],pad,axis=1),x],axis=1)*gain+offset
            _,features=algo.signal_features(y);peaks=coarse_peaks(features);_,hits=verify_peaks(y,peaks)
            own=[h for h in hits if h['record_index']==index and h['strong_candidate'] and abs(h['target_original_clock_seconds']-h['query_original_clock_seconds']-shift)<=1/32]
            count=len({h['query_original_clock_seconds'] for h in own});assert count>=2,'POSITIVE_CONTROL_NOT_RECOVERED'
            proof.append({'record_id':r['record_id'],'shift_seconds':shift,'gain':gain,'offset':offset,'separated_hits':count})
    rng=np.random.default_rng(20261130);t=rng.normal(size=(4,19200)).astype(np.float32);y=rng.normal(size=(4,19968)).astype(np.float32);y[1,384:384+19200]=t[1]
    assert CACHE.curves(y,t,template_key='oxygen_only').max()<.95
    assert not CACHE.curves(np.ones((4,19968),np.float32),np.ones((4,19200),np.float32),template_key='constant').any()
    dump(a.output/'controls.json',{'status':'PASS','batch_sha256':sha(a.output/'batch.json'),'positive_controls':proof,
      'shared_oxygen_only_not_duplicate':True,'constant_not_duplicate':True})


def baseline(a):
    progress=json.loads((a.baseline_cache/'progress.json').read_text());assert progress['status']=='COMPLETE' and progress['verified']==5542
    control=json.loads((a.output/'controls.json').read_text());assert control['status']=='PASS' and control['batch_sha256']==sha(a.output/'batch.json')
    paths=sorted((a.baseline_cache/'receipts').glob('*.json'));assert len(paths)==5542
    pending=[(p,a.output) for p in paths if not (a.output/'baseline_results'/p.name).exists()];done=5542-len(pending);errors=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers,initializer=initialize,initargs=(a.output,a.reference_code)) as pool:
        jobs={pool.submit(baseline_one,item):item[0].name for item in pending}
        for f in concurrent.futures.as_completed(jobs):
            try:f.result();done+=1
            except Exception as e:errors.append({'file':jobs[f],'error':type(e).__name__+': '+str(e)})
            if (done+len(errors))%50==0:
                dump(a.output/'baseline_progress.json',{'status':'RUNNING','complete':done,'expected':5542,'errors':errors});print('SCREENED',done,'ERRORS',len(errors),flush=True)
    dump(a.output/'baseline_progress.json',{'status':'COMPLETE' if done==5542 and not errors else 'INCOMPLETE','complete':done,'expected':5542,'errors':errors,
      'batch_sha256':sha(a.output/'batch.json'),'baseline_cache_progress_sha256':sha(a.baseline_cache/'progress.json'),'script_sha256':sha(Path(__file__))})


def main():
    global algo
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['prepare','controls','baseline'])
    for key in ['output','reference-code','candidates','baseline-cache']:p.add_argument('--'+key,type=Path,required=key in ['output','reference-code'])
    p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=100);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    assert 1<=a.limit<=200 and 1<=a.workers<=6 and a.offset>=0
    assert 'experiment_ready' not in a.output.resolve().parts
    sys.path.insert(0,str(a.reference_code/'dataset'));from experiment_ready.remaining_v1 import dedup_algorithm as algo
    {'prepare':prepare,'controls':controls,'baseline':baseline}[a.phase](a)


if __name__=='__main__':main()

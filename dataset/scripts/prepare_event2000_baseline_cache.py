"""Privately bind MESA/MrOS comparison signals to the prior complete audit.

Signal-only, no labels. The cache and receipts contain protected cohort IDs and
waveforms and MUST stay on the authorized research server, outside GitHub.
This is cache preparation, not a duplicate-screen result or an admission.
"""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
import argparse, concurrent.futures, hashlib, json, sys, time
import numpy as np
import h5py

EXPECTED_MANIFEST='2a2689e0b420039dbdc1b9d29a93eaf028c28e075ee4a6004da83bf18e7e0bab'
CHANNELS=['Flow','SpO2','Thor','Abdo']


def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()


def dump(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.pending')
    tmp.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n');tmp.replace(p)


def one(args):
    ordinal,row,old,out=args;start=time.time();source=row['source'];p=Path(source['path'])
    stat=p.stat();assert stat.st_size==source['size'] and stat.st_mtime_ns==source['mtime_ns'],'BASELINE_HDF_CHANGED'
    assert old['complete'] and old['record_id']==row['record_id'] and old['cohort']==row['cohort']
    with h5py.File(p,'r') as h:
        assert int(h['info'].attrs['target_fs'])==32 and int(h['info'].attrs['trim_seconds'])==900
        x=np.stack([np.asarray(h[c]['signal_samples'][:],np.float32) for c in CHANNELS])
    assert [*x.shape]==old['shape']
    checks={c:hashlib.sha256(np.asarray(x[k],dtype='<f4').tobytes()).hexdigest() for k,c in enumerate(CHANNELS)}
    assert checks==old['channel_sha256'],'PREVIOUS_FULL_WAVEFORM_AUDIT_MISMATCH'
    assert (p.stat().st_size,p.stat().st_mtime_ns)==(stat.st_size,stat.st_mtime_ns)
    # Write a private mmap cache for random-access full32Hz lag verification.
    dest=out/'signals'/f'{ordinal:05}.npy';tmp=dest.with_suffix('.npy.pending')
    with tmp.open('wb') as f:np.save(f,x,allow_pickle=False)
    tmp.replace(dest)
    n=x.shape[1]//32
    oxygen=x[1,:n*32].reshape(n,32).mean(axis=1,dtype=np.float64)
    thor=np.abs(np.diff(x[2,:n*32],prepend=x[2,:1])).reshape(n,32).mean(axis=1,dtype=np.float64)
    features=np.asarray([oxygen,thor],np.float32);fp=out/'features'/f'{ordinal:05}.npz'
    np.savez_compressed(fp,features_1Hz=features)
    r={'ordinal':ordinal,'record_id':row['record_id'],'cohort':row['cohort'],'status':'PRIVATE_CACHE_VERIFIED',
      'original_source':source,'previous_channel_sha256':checks,'shape':list(x.shape),'signal_path':str(dest),
      'signal_sha256':sha(dest),'features_path':str(fp),'features_sha256':sha(fp),
      'full32_waveform_matches_previous_audit':True,'labels_read':False,'public_redistribution_allowed':False,
      'elapsed_seconds':time.time()-start}
    dump(out/'receipts'/f'{ordinal:05}.json',r);return r


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['manifest','previous-audit','output']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args();assert 1<=a.workers<=6
    assert sha(a.manifest)==EXPECTED_MANIFEST
    rows=json.loads(a.manifest.read_text())['rows'];old=[json.loads(l) for l in a.previous_audit.read_text().splitlines()]
    old={r['ordinal']:r for r in old if r['complete']};assert len(rows)==len(old)==5542
    out=a.output.resolve();assert 'experiment_ready' not in out.parts and '.git' not in out.parts
    for name in ['signals','features','receipts']:(out/name).mkdir(parents=True,exist_ok=True)
    done={};pending=[]
    for i,row in enumerate(rows):
        rp=out/'receipts'/f'{i:05}.json'
        if rp.exists():
            r=json.loads(rp.read_text())
            if r['status']=='PRIVATE_CACHE_VERIFIED' and r['original_source']==row['source'] and r['previous_channel_sha256']==old[i]['channel_sha256']:
                assert sha(r['signal_path'])==r['signal_sha256'] and sha(r['features_path'])==r['features_sha256']
                done[i]=r;continue
        pending.append((i,row,old[i],out))
    failures=[]
    def progress(status):
        dump(out/'progress.json',{'status':status,'expected':5542,'verified':len(done),'failures':failures,
          'manifest_sha256':EXPECTED_MANIFEST,'previous_audit_sha256':prior_sha,'script_sha256':script_sha,
          'labels_read':False,'cache_is_private_not_for_publication':True})
    prior_sha=sha(a.previous_audit);script_sha=sha(Path(__file__));progress('RUNNING')
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as pool:
        jobs={pool.submit(one,item):item[0] for item in pending}
        for f in concurrent.futures.as_completed(jobs):
            try:r=f.result();done[r['ordinal']]=r
            except Exception as e:failures.append({'ordinal':jobs[f],'error':type(e).__name__+': '+str(e)})
            if (len(done)+len(failures))%50==0:progress('RUNNING');print('CACHE_VERIFIED',len(done),'FAILED',len(failures),flush=True)
    progress('COMPLETE' if len(done)==5542 and not failures else 'INCOMPLETE')


if __name__=='__main__':main()

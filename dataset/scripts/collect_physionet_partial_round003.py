"""Fixed three-record pilots from previously excluded partial-signal sources."""
import concurrent.futures,hashlib,json,os,time
from pathlib import Path
from urllib.request import Request,urlopen
from stage_two_tier_payloads import REPO,dump,sha

CACHE=REPO/'private_cache/two_tier_round003'
OUT=REPO/'dataset/catalog/two_tier/round003'

def checksum_manifest(source):
    return {line.split(maxsplit=1)[1].lstrip('*'):line.split()[0] for line in (CACHE/(source+'_SHA256SUMS.txt')).read_text('ascii').splitlines() if line.strip()}

def collect(job):
    source,name,expected=job;dest=CACHE/source/name;dest.parent.mkdir(parents=True,exist_ok=True)
    url=f'https://physionet.org/files/{source}/1.0.0/{name}'
    if not dest.exists() or sha(dest)!=expected:
        temp=dest.with_suffix(dest.suffix+'.part')
        with urlopen(Request(url,headers={'User-Agent':'SleepFM-public-data-audit/1.0'}),timeout=90) as response,temp.open('wb') as f:
            if response.status!=200:raise ValueError('Expected complete public response')
            count=0
            while True:
                block=response.read(4*1024**2)
                if not block:break
                f.write(block);count+=len(block)
                if count%(32*1024**2)==0:print(json.dumps({'downloading':source+'/'+name,'MiB':count//1024**2}),flush=True)
        if sha(temp)!=expected:raise ValueError('Official SHA256 mismatch')
        os.replace(temp,dest)
    return {'source':source,'path':dest.relative_to(CACHE).as_posix(),'bytes':dest.stat().st_size,'sha256':expected,'url':url,'official_sha256_match':True}

def main():
    jobs=[];selections={}
    for source in ['cebsdb','sleep-edfx']:
        manifest=checksum_manifest(source)
        if source=='cebsdb':
            ids=['b001','m018','p020'];names=[r+ext for r in ids for ext in ['.hea','.dat','.atr']]+['README.txt','info.txt','RECORDS','RECORDS.txt']
        else:
            ids=['SC4001E0','SC4401E0','SC4822G0'];names=[]
            for r in ids:
                psg='sleep-cassette/'+r+'-PSG.edf';assert psg in manifest
                hyp=[n for n in manifest if n.startswith('sleep-cassette/'+r[:6]) and n.endswith('-Hypnogram.edf')]
                assert len(hyp)==1
                names.extend([psg,hyp[0]])
            names+=['RECORDS','SC-subjects.xls']
        selections[source]={'fixed_record_ids':ids,'selected_files':names,'selection_before_waveform_results':True,'strict_training_nights_added':0}
        jobs.extend((source,n,manifest[n]) for n in names)
    dump(OUT/'PILOT_SELECTION.json',selections)
    files=[];errors=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures={pool.submit(collect,j):j for j in jobs}
        for future in concurrent.futures.as_completed(futures):
            try:
                r=future.result();files.append(r);print(json.dumps({'verified_download':r['path'],'bytes':r['bytes']}),flush=True)
            except Exception as e:errors.append({'job':futures[future][:2],'error':str(e)});print(json.dumps(errors[-1]),flush=True)
            dump(OUT/'DOWNLOAD_MANIFEST.json',{'files':files,'errors':errors,'waveform_audit_complete':False,'training_admission':False})
    print(json.dumps({'downloaded_files':len(files),'errors':errors,'continue_next_worklist_task':True}),flush=True)

if __name__=='__main__':main()

"""Download pinned open-licensed pilot originals, then explicitly selected expansion."""
import argparse,concurrent.futures,hashlib,json,os
from urllib.request import Request,urlopen
from stage_two_tier_payloads import REPO,dump,sha

OUT=REPO/'dataset/catalog/two_tier/round004';CACHE=REPO/'private_cache/two_tier_round004'

def fetch(job):
    rid,item=job;path=CACHE/rid/item['key'];path.parent.mkdir(parents=True,exist_ok=True)
    expected=item['checksum'].removeprefix('md5:')
    if not path.exists() or hashlib.md5(path.read_bytes()).hexdigest()!=expected:
        temp=path.with_suffix(path.suffix+'.part')
        with urlopen(Request(item['url'],headers={'User-Agent':'SleepFM-public-data-audit/1.0'}),timeout=90) as response,temp.open('wb') as f:
            if response.status!=200:raise ValueError('Expected full public response')
            for block in iter(lambda:response.read(1024**2),b''):f.write(block)
        if temp.stat().st_size!=item['bytes'] or hashlib.md5(temp.read_bytes()).hexdigest()!=expected:raise ValueError('Official size or MD5 mismatch')
        os.replace(temp,path)
    return {'source_record':rid,'path':path.relative_to(CACHE).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path),'publisher_md5':expected,'url':item['url'],'license':'CC-BY-4.0'}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['pilot','expand_lig'],default='pilot');a=parser.parse_args();jobs=[]
    if a.stage=='expand_lig':
        gate=json.loads((OUT/'LIG_pilot_gate.json').read_text('utf8'));assert gate['expand_for_partial_use'] is True
    for rid in ['18451416','22101287']:
        if a.stage=='expand_lig' and rid!='18451416':continue
        source=json.loads((OUT/(rid+'_source_manifest.json')).read_text('utf8'))
        assert source['access_right']=='open' and source['license']['id']=='cc-by-4.0'
        chosen=source['files']
        if rid=='18451416' and a.stage=='pilot':chosen=[f for f in chosen if f['key'] in ['README.md','SpO2_reference.csv','signal_01.csv','signal_45.csv','signal_89.csv']]
        jobs.extend((rid,f) for f in chosen)
    dest=OUT/'DOWNLOAD_MANIFEST.json';prior=json.loads(dest.read_text('utf8')) if dest.exists() else {'files':[],'errors':[]};files={r['path']:r for r in prior['files']};errors=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures={pool.submit(fetch,j):j for j in jobs}
        for fut in concurrent.futures.as_completed(futures):
            try:r=fut.result();files[r['path']]=r;print(json.dumps({'downloaded_verified':r['path'],'bytes':r['bytes']}),flush=True)
            except Exception as e:errors.append({'source_record':futures[fut][0],'file':futures[fut][1]['key'],'error':str(e)});print(json.dumps(errors[-1]),flush=True)
            dump(dest,{'stage':a.stage,'files':list(files.values()),'errors':errors,'strict_training_nights_added':0})
    print(json.dumps({'files_complete':len(files),'errors':errors,'continue_next_worklist_task':True}),flush=True)

if __name__=='__main__':main()

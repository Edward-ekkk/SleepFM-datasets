"""Read the official public PSG-Audio V3 file tree, retaining duplicate aliases.

No downloads or experiment admissions. Only the three documented data folders
are traversed; unrelated folders at the public site root are not interpreted.
"""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,concurrent.futures,hashlib,json,time,urllib.request
API='https://www.scidb.cn/api/gin-sdb-filetree/public/file/childrenFileListByPath'
DATASET='778740145531650048'


def listing(path,cache):
    assert path.startswith('/V3/APNEA_')
    key=hashlib.sha256(path.encode()).hexdigest();target=cache/(key+'.json')
    if target.exists():return json.loads(target.read_text())
    allrows=[];start=0
    while True:
        body={'dataSetId':DATASET,'version':'V3','path':path,'lastIndex':start,'pageSize':200}
        request=urllib.request.Request(API,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','User-Agent':'SleepFM-public-source-audit/1.0'})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request,timeout=45) as f:data=json.load(f)
                assert data['code']==20000;break
            except Exception:
                if attempt==2:raise
                time.sleep(2+attempt*2)
        entries=data['data']
        if not entries:break
        assert all(r['path'].startswith(path+'/') for r in entries)
        assert all(r['index']>=start for r in entries)
        allrows.extend(entries);new=max(r['index'] for r in entries)+1;assert new>start;start=new
        if len(entries)<200:break
    # The official tree can list one file ID at multiple indices/versions.
    # Keep those source aliases; require progress in the index cursor instead.
    assert len({(r['index'],r['id'],r['path']) for r in allrows})==len(allrows),'PAGINATION_REPEATED_POSITION'
    target.write_text(json.dumps(allrows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return allrows


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--workers',type=int,default=3);a=p.parse_args()
    assert 1<=a.workers<=4
    out=a.output.resolve();cache=out/'pages';cache.mkdir(parents=True,exist_ok=True)
    roots=['/V3/APNEA_EDF','/V3/APNEA_RML','/V3/APNEA_RML_clean'];pending=roots[:];seen=set();files=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        while pending:
            batch=[s for s in pending if s not in seen];pending=[]
            for path,entries in zip(batch,pool.map(lambda s:listing(s,cache),batch)):
                seen.add(path)
                for r in entries:
                    if r['dir']:pending.append(r['path'])
                    else:files.append(r)
            print(json.dumps({'directories_done':len(seen),'source_file_entries':len(files),'pending_directories':len(pending)}),flush=True)
    # Preserve all source entries; exact content aliases are grouped, not new cases.
    grouped=defaultdict(list)
    # Publisher versions differ in hexadecimal letter case as well as file ID.
    # Hash spelling is not a content version. Raw responses remain unchanged.
    for r in files:grouped[(r['path'],(r.get('md5') or '').lower(),r['size'])].append(r['id'])
    canonical=[]
    for (path,md5,size),ids in sorted(grouped.items()):canonical.append({'path':path,'official_md5':md5,'bytes':size,'source_file_ids':ids,'same_path_content_aliases':len(ids),'raw_payload_verified':False})
    (out/'official_file_entries.json').write_text(json.dumps(files,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (out/'official_files_canonical.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in canonical),encoding='utf-8')
    result={'status':'OFFICIAL_MANIFEST_COMPLETE_NOT_PAYLOAD_VALIDATED','source_url':'https://doi.org/10.11922/sciencedb.00345',
      'dataset_id':DATASET,'version':'V3','documented_root_folders_only':roots,'directories':len(seen),'file_entries':len(files),
      'canonical_path_content_entries':len(canonical),'exact_path_content_alias_entries':len(files)-len(canonical),
      'bytes_per_canonical_path_content':sum(r['bytes'] for r in canonical),'by_suffix':dict(Counter(Path(r['path']).suffix.lower() for r in canonical)),
      'manifest_sha256':hashlib.sha256((out/'official_files_canonical.jsonl').read_bytes()).hexdigest(),'experiment_ready':False}
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)


if __name__=='__main__':main()

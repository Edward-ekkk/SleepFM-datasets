"""Acquire selected official PSG-Audio V1/V2 original nights into quarantine.

Versions are provenance, never additional records. Resumes interrupted objects
and verifies publisher MD5; no automatic experiment admission or raw publication.
"""
from pathlib import Path, PurePosixPath
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
import argparse, json, time
from download_psgaudio_legacy_objects import download


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--version',choices=['V1','V2'],default='V2')
    p.add_argument('--limit',type=int,default=18)
    p.add_argument('--workers',type=int,default=3)
    a=p.parse_args();assert 1<=a.workers<=4 and a.limit>=1
    root=a.root.resolve();assert 'experiment_ready'not in root.parts
    root.mkdir(parents=True,exist_ok=True)
    rows=[json.loads(s)for s in a.manifest.read_text().splitlines()if s.strip()]
    assert rows and all(x['path'].startswith('/'+a.version+'/')for x in rows)
    groups=defaultdict(list)
    for x in rows:
        q=PurePosixPath(x['path'])
        assert q.suffix.lower()in ['.edf','.rml']
        rid=q.parent.name if q.suffix.lower()=='.edf'else q.stem
        groups[rid].append(x)
    ordered=sorted(groups,key=lambda k:(sum(x['bytes']for x in groups[k]),k))[:a.limit]
    selected=[x for rid in ordered for x in groups[rid]]
    for rid in ordered:
        assert any(x['path'].startswith('/'+a.version+'/APNEA_EDF/'+rid+'/')for x in groups[rid])
        assert sum(x['path']=='/'+a.version+'/APNEA_RML/'+rid+'.rml'for x in groups[rid])==1
    objects={}
    for x in selected:
        key=(x['official_md5'].lower(),PurePosixPath(x['path']).suffix.lower())
        if key in objects:assert objects[key]['bytes']==x['bytes']
        else:objects[key]=x
    (root/'selected_path_manifest.json').write_text(json.dumps(selected,indent=2)+'\n')
    results=[];failures=[];started=time.time()
    def progress(status):
        verified={x['official_md5'].lower()for x in results}
        complete=[rid for rid in ordered if all(x['official_md5'].lower()in verified for x in groups[rid])]
        out=dict(status=status,selected_version=a.version,selected_records=ordered,planned_objects=len(objects),planned_bytes=sum(x['bytes']for x in objects.values()),verified_objects=len(results),verified_bytes=sum(x['bytes']for x in results),complete_records=complete,failures=failures,elapsed_seconds=time.time()-started,experiment_ready=False)
        tmp=root/'progress.json.tmp';tmp.write_text(json.dumps(out,indent=2)+'\n');tmp.replace(root/'progress.json')
    progress('RUNNING')
    queue=sorted(objects.values(),key=lambda x:(ordered.index(PurePosixPath(x['path']).parent.name if x['path'].endswith('.edf')else PurePosixPath(x['path']).stem),0 if x['path'].endswith('.rml')else 1,x['path']))
    with ThreadPoolExecutor(max_workers=a.workers)as pool:
        pending={pool.submit(download,root,x,False):x for x in queue}
        for future in as_completed(pending):
            x=pending[future]
            try:
                value=future.result();results.append(value)
                with (root/'verified_objects.jsonl').open('a')as f:f.write(json.dumps(value)+'\n')
                print('VERIFIED',x['path'],x['bytes'],flush=True)
            except Exception as e:
                failures.append(dict(path=x['path'],error=type(e).__name__+': '+str(e)))
                print('FAILED',x['path'],type(e).__name__,flush=True)
            progress('RUNNING')
    progress('SOURCE_FILES_VERIFIED_NOT_ADMITTED'if not failures else 'HAS_DOWNLOAD_FAILURES')


if __name__=='__main__':main()

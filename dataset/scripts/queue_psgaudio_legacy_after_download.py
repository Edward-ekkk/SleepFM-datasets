"""Run a disjoint original-record queue after a confirmed existing downloader.

This Linux-server coordinator checks the real parent process, retains separate
output/code provenance, and starts download plus native/CURRENT checks only.
It performs no admission, publication, training or baseline modification.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,subprocess,sys,time


def dump(path,value):
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(value,indent=2)+'\n');tmp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['root','manifest','output','native-output','reference-code','wait-for-launch']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--source-version',choices=['V1','V2'],required=True)
    parser.add_argument('--workers',type=int,default=3);a=parser.parse_args()
    assert 1<=a.workers<=4
    for path in [a.root,a.output,a.native_output]:assert 'experiment_ready'not in path.resolve().parts
    a.root.mkdir(parents=True,exist_ok=True);receipt=a.root/'queue_progress.json'
    assert not receipt.exists(),'DO_NOT_DUPLICATE_QUEUE_COORDINATOR'
    rows=[json.loads(s)for s in a.manifest.read_text().splitlines()if s.strip()]
    ids={PurePosixPath(x['path']).parent.name for x in rows if x['path'].endswith('.edf')}
    assert ids and all(x['path'].startswith('/'+a.source_version+'/')for x in rows)
    parent=json.loads(a.wait_for_launch.read_text());cmd=parent['command'];pid=int(parent['pid'])
    parent_manifest=Path(cmd[cmd.index('--manifest')+1])
    prior=[json.loads(s)for s in parent_manifest.read_text().splitlines()if s.strip()]
    prior_ids={PurePosixPath(x['path']).parent.name for x in prior if x['path'].endswith('.edf')}
    assert ids.isdisjoint(prior_ids),'SOURCE_RECORD_OVERLAP'
    assert {x['official_md5']for x in rows if x['path'].endswith('.edf')}.isdisjoint(
        {x['official_md5']for x in prior if x['path'].endswith('.edf')}),'SOURCE_CONTAINER_OVERLAP'
    state={'status':'WAITING_FOR_EXISTING_DOWNLOAD','selected_records':sorted(ids),
           'manifest_sha256':hashlib.sha256(a.manifest.read_bytes()).hexdigest(),
           'parent_pid':pid,'experiment_ready':False}
    while True:
        q=Path('/proc')/str(pid)
        try:
            actual=(q/'cmdline').read_bytes().decode().strip('\0').split('\0')
            process=(q/'stat').read_text().split()
            alive=actual==cmd and process[2]!='Z'
        except FileNotFoundError:alive=False
        state.update(parent_live_now=alive,checked_epoch=time.time());dump(receipt,state)
        if not alive:break
        time.sleep(20)
    scripts=Path(__file__).resolve().parent
    download=[sys.executable,'-u',str(scripts/'download_psgaudio_legacy.py'),'--root',str(a.root),
              '--manifest',str(a.manifest),'--version',a.source_version,'--limit',str(len(ids)),
              '--workers',str(a.workers)]
    watcher=[sys.executable,'-u',str(scripts/'watch_psgaudio_legacy_candidates.py'),'--root',str(a.root),
             '--manifest',str(a.manifest),'--output',str(a.output),'--native-output',str(a.native_output),
             '--reference-code',str(a.reference_code),'--source-version',a.source_version,'--watch']
    with(a.root/'download.log').open('ab')as log:
        dl=subprocess.Popen(download,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    dump(a.root/'launch_download.json',{'pid':dl.pid,'command':download,'started_epoch':time.time()})
    for _ in range(30):
        if(a.root/'progress.json').exists():break
        assert dl.poll()is None,'DOWNLOAD_START_FAILED'
        time.sleep(1)
    assert(a.root/'progress.json').exists(),'DOWNLOAD_PROGRESS_NOT_CREATED'
    with(a.root/'watcher.log').open('ab')as log:
        watch=subprocess.Popen(watcher,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    dump(a.root/'launch_watcher.json',{'pid':watch.pid,'command':watcher,'started_epoch':time.time()})
    state.update(status='DOWNLOAD_AND_NATIVE_CURRENT_RUNNING',download_pid=dl.pid,watcher_pid=watch.pid,checked_epoch=time.time());dump(receipt,state)
    state['download_returncode']=dl.wait();state['watcher_returncode']=watch.wait()
    state.update(status='WORKERS_FINISHED_NOT_ADMITTED',checked_epoch=time.time());dump(receipt,state)


if __name__=='__main__':main()

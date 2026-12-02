"""Download official PSG-Audio payloads into quarantine, verifying publisher MD5.

Aliases are one object; differing versions are separate objects. No annotations
are selected as truth and no downloaded code is executed. RML is private raw
source material: only de-identified interval derivatives may later be published.
"""
from pathlib import Path, PurePosixPath
import argparse, concurrent.futures, hashlib, json, re, time, urllib.request, urllib.parse


def digests(path):
    m, s = hashlib.md5(), hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(4*1024**2), b''):
            m.update(b); s.update(b)
    return m.hexdigest(), s.hexdigest()


def download(root, row, mirror=False):
    md5 = row['official_md5'].lower(); assert re.fullmatch('[a-f0-9]{32}', md5)
    suffix = PurePosixPath(row['path']).suffix.lower(); assert suffix in ['.edf', '.rml']
    p = root/'objects'/(md5+suffix); p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.stat().st_size == row['bytes']:
        actual, sha = digests(p)
        if actual == md5:
            return dict(row, downloaded_path=str(p), sha256=sha, official_md5_verified=True)
    for attempt in range(3):
        try:
            fid = row['source_file_ids'][0]; assert re.fullmatch('[a-f0-9]{24}', fid)
            url='https://china.scidb.cn/download?fileId='+fid
            if mirror and suffix=='.edf' and attempt<2:
                assert row['path'].startswith('/V3/APNEA_EDF/')
                url='https://huggingface.co/datasets/Samuelsantos777/psg-audio-v3-unofficial-mirror/resolve/main/'+urllib.parse.quote(row['path'][4:],safe='/')
            req = urllib.request.Request(url,
                  headers={'User-Agent':'SleepFM-public-source-audit/1.0'})
            part = p.with_suffix(p.suffix+'.part'); m, s = hashlib.md5(), hashlib.sha256(); size = 0
            with urllib.request.urlopen(req, timeout=120) as f, part.open('wb') as out:
                assert f.status == 200, 'EXPECTED_COMPLETE_PUBLIC_PAYLOAD'
                for b in iter(lambda:f.read(4*1024**2), b''):
                    size += len(b); assert size <= row['bytes'], 'UNEXPECTED_PAYLOAD_SIZE'
                    out.write(b); m.update(b); s.update(b)
            assert size == row['bytes'] and m.hexdigest() == md5, 'OFFICIAL_MD5_OR_LENGTH_MISMATCH'
            part.replace(p)
            return dict(row, downloaded_path=str(p), sha256=s.hexdigest(), official_md5_verified=True,download_route=url)
        except Exception:
            if attempt == 2: raise
            time.sleep(2+attempt*3)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, required=True); p.add_argument('--root', type=Path, required=True)
    p.add_argument('--limit', type=int, default=1); p.add_argument('--workers', type=int, default=3)
    p.add_argument('--all-rml', action='store_true')
    p.add_argument('--mirror', action='store_true',help='Try a public CC-BY4 mirror, still requiring the official publisher MD5; fall back to official download.')
    a=p.parse_args()
    assert 1 <= a.limit <= 287 and 1 <= a.workers <= 4
    root=a.root.resolve(); assert 'experiment_ready' not in root.parts; root.mkdir(parents=True, exist_ok=True)
    entries=[json.loads(l) for l in a.manifest.read_text(encoding='utf-8').splitlines() if l.strip()]
    edfs=[r for r in entries if r['path'].startswith('/V3/APNEA_EDF/') and r['path'].lower().endswith('.edf')]
    records=sorted({PurePosixPath(r['path']).parent.name for r in edfs})[:a.limit]
    selected=[r for r in edfs if PurePosixPath(r['path']).parent.name in records]
    selected += [r for r in entries if r['path'].lower().endswith('.rml') and (a.all_rml or PurePosixPath(r['path']).stem in records)]
    objects={}
    for r in selected:
        key=(r['official_md5'].lower(),PurePosixPath(r['path']).suffix.lower())
        if key in objects: assert objects[key]['bytes']==r['bytes']
        else: objects[key]=r
    (root/'selected_path_manifest.json').write_text(json.dumps(selected,indent=2)+'\n')
    results=[]; failures=[]
    def progress(status):
        verified={r['official_md5'].lower() for r in results}
        complete=sum(all(r['official_md5'].lower() in verified for r in selected
                     if r['path'].startswith('/V3/APNEA_EDF/'+rid+'/') or r['path']=='/V3/APNEA_RML/'+rid+'.rml') for rid in records)
        data={'status':status,'selected_records':records,'planned_objects':len(objects),
          'verified_objects':len(results),'verified_bytes':sum(r['bytes'] for r in results),
          'records_with_all_selected_EDF_and_original_RML_verified':complete,
          'failures':failures,'experiment_ready':False}
        tmp=root/'progress.json.tmp';tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(root/'progress.json')
    progress('RUNNING')
    # Annotations first, then contiguous record groups: finish whole nights early
    # so native auditing can advance while the remaining corpus downloads.
    queue=sorted(objects.values(),key=lambda r:(0 if r['path'].lower().endswith('.rml') else 1,r['path']))
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures={pool.submit(download,root,r,a.mirror):r for r in queue}
        for f in concurrent.futures.as_completed(futures):
            r=futures[f]
            try:
                result=f.result();results.append(result)
                with (root/'verified_objects.jsonl').open('a') as out:out.write(json.dumps(result)+'\n')
                print('VERIFIED',r['official_md5'],r['bytes'],flush=True)
            except Exception as e:
                failures.append({'path':r['path'],'error':type(e).__name__+': '+str(e)})
                print('FAILED',r['path'],type(e).__name__,flush=True)
            progress('RUNNING')
    progress('SOURCE_FILES_VERIFIED_NOT_ADMITTED' if not failures else 'HAS_DOWNLOAD_FAILURES')


if __name__=='__main__': main()

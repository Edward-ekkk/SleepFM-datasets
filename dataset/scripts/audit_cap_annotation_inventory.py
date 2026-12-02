"""Download/hash every original CAP text annotation and inventory event types.

No waveform download or source executable is needed to establish whether the
published annotation files expose respiratory event supervision.
"""
from pathlib import Path
from collections import Counter
import argparse,concurrent.futures,hashlib,json,time,urllib.request
BASE='https://physionet.org/files/capslpdb/1.0.0/'


def sha(b):return hashlib.sha256(b).hexdigest()


def fetch(root,name,expected=None):
    assert Path(name).name==name
    p=root/name
    if p.is_file() and expected and sha(p.read_bytes())==expected:return p.read_bytes()
    for attempt in range(3):
        try:
            with urllib.request.urlopen(BASE+name,timeout=30) as f:b=f.read(2_000_000)
            assert len(b)<2_000_000,'UNEXPECTED_ANNOTATION_SIZE'
            if expected:assert sha(b)==expected,'OFFICIAL_SHA256_MISMATCH'
            p.write_bytes(b);return b
        except Exception:
            if attempt==2:raise
            time.sleep(2)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert 'experiment_ready' not in a.root.resolve().parts and 'experiment_ready' not in a.output.resolve().parts
    a.root.mkdir(parents=True,exist_ok=True);data=fetch(a.root,'SHA256SUMS.txt')
    expected={line.split(maxsplit=1)[1].lstrip('*'):line.split()[0] for line in data.decode().splitlines()}
    names=sorted(name for name in expected if name.endswith('.txt') and name!='SHA256SUMS.txt');assert len(names)==108
    def check(name):
        b=fetch(a.root,name,expected[name]);lines=b.decode('latin1').splitlines()
        index=next(i for i,line in enumerate(lines) if 'Event' in line and 'Duration' in line and 'Time' in line)
        head=lines[index].split('\t');column=head.index('Event');counts=Counter();bad=0
        for line in lines[index+1:]:
            if not line.strip():continue
            cells=line.split('\t')
            if len(cells)!=len(head):bad+=1;continue
            counts[cells[column]]+=1
        assert counts,'EMPTY_EVENT_REPORT'
        return {'record_id':name[:-4],'official_sha256':expected[name],'bytes':len(b),'all_rows_parsed':not bad,
          'malformed_source_rows':bad,'event_counts':dict(counts),
          'source_parse_status':'PASS' if not bad else 'HOLD_ORIGINAL_FILE_HAS_MALFORMED_EVENT_ROWS'}
    results=[];errors=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(check,name):name for name in names}
        for f in concurrent.futures.as_completed(jobs):
            try:results.append(f.result())
            except Exception as e:errors.append({'file':jobs[f],'error':type(e).__name__+': '+str(e)})
            if (len(results)+len(errors))%10==0:print('ANNOTATIONS',len(results),'ERRORS',len(errors),flush=True)
    events=Counter()
    for r in results:events.update(r['event_counts'])
    result={'status':'ANNOTATION_INVENTORY_COMPLETE_REVIEW_REQUIRED' if len(results)==108 and not errors else 'INCOMPLETE',
      'source_url':'https://physionet.org/content/capslpdb/1.0.0/','original_annotation_records':len(results),
      'official_checksum_manifest_sha256':sha(data),'event_counts':dict(events),'records':sorted(results,key=lambda r:r['record_id']),
      'records_with_malformed_source_rows':sum(not r['all_rows_parsed'] for r in results),
      'errors':errors,'waveforms_downloaded_or_verified':False,'experiment_ready':False,'script_sha256':sha(Path(__file__).read_bytes())}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['status','original_annotation_records','event_counts','errors']}),flush=True)


if __name__=='__main__':main()

"""Inspect pinned public sample headers and entire matching native scoring files."""
import argparse,hashlib,json,re,urllib.request
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import quote
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-dir',type=Path,required=True)
args=parser.parse_args()
P=args.output_dir.resolve()
if 'experiment_ready' in P.parts: raise ValueError('Discovery evidence must stay outside experiment_ready')
P.mkdir(parents=True,exist_ok=True)
MANIFEST=Path(__file__).resolve().parents[1]/'catalog/event2000/evidence/round117_sleepstudio_files.json'
COMMIT='4893371e8890f363f72c180cafba9253239c426d'
BASE=f'https://raw.githubusercontent.com/CCS-NIMHANS/CCS_SleepStudio/{COMMIT}/'
FILES=json.loads(MANIFEST.read_text(encoding='utf-8'))
OUT=P/'sleepstudio';OUT.mkdir(exist_ok=True)
def get(path,end=None):
    req=urllib.request.Request(BASE+quote(path,safe='/'),headers={'User-Agent':'SleepFM-public-source-verifier',**({'Range':f'bytes=0-{end}'} if end is not None else {})})
    with urllib.request.urlopen(req,timeout=45) as r:
        if end is not None:
            assert r.status==206 and r.headers.get('Content-Range','').startswith(f'bytes 0-{end}/'), 'range semantics not honored'
            return r.read(end+1)
        return r.read()
def header(b):
    n=int(b[252:256]);h=int(b[184:192]);assert h==256*(n+1) and len(b)>=h
    spr=[int(b[256+216*n+i*8:256+216*n+(i+1)*8]) for i in range(n)]
    return {'signals':n,'header_bytes':h,'labels':[b[256+i*16:256+(i+1)*16].decode('latin1').strip() for i in range(n)],'samples_per_record':spr,'records':int(b[236:244]),'record_seconds':float(b[244:252])}
results=[]
for f in FILES:
    if not f['path'].endswith('.edf'):continue
    r={'path':f['path'],'git_blob_sha1':f['sha'],'source_bytes':f['size'],'source_commit':COMMIT}
    try:
        if '/ManualScorings/' in f['path']:
            b=get(f['path']);assert len(b)==f['size'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==f['sha']
            (OUT/('scoring_'+Path(f['path']).name)).write_bytes(b)
            h=header(b);assert h['labels']==['EDF Annotations']; assert len(b)==h['header_bytes']+h['records']*2*sum(h['samples_per_record'])
            labels=Counter();onsets=[];durations=[]
            for raw in b[h['header_bytes']:].split(b'\0'):
                if not raw:continue
                parts=raw.split(b'\x14');times=parts[0].split(b'\x15');onsets.append(float(times[0]))
                if len(times)>1:durations.append(float(times[1]))
                for text in parts[1:]:
                    if text:labels[text.decode('utf-8')]+=1
            r.update(scope='COMPLETE_NATIVE_SCORING_FILE',sha256=hashlib.sha256(b).hexdigest(),edf=h,annotation_text_counts=dict(labels),tal_entries=len(onsets),onset_min=min(onsets),onset_max=max(onsets),duration_values=sorted(set(durations)))
        else:
            b=get(f['path'],255);assert len(b)==256;hb=int(b[184:192]);b=get(f['path'],hb-1);assert len(b)==hb
            (OUT/('header_'+Path(f['path']).name+'.bin')).write_bytes(b)
            h=header(b);assert f['size']==h['header_bytes']+h['records']*2*sum(h['samples_per_record'])
            r.update(scope='HEADER_ONLY_FULL_WAVEFORM_NOT_DOWNLOADED',header_sha256=hashlib.sha256(b).hexdigest(),edf=h,declared_full_size_matches_tree=True)
        r['status']='NATIVE_SAMPLE_REVIEWED_NOT_ADMITTED'
    except Exception as e:r.update(status='HOLD_CHECK',error=f'{type(e).__name__}: {e}')
    results.append(r)
    if r['status']=='HOLD_CHECK':
        # A failed access or range contract is a stop, not a retry at another host.
        break
report={'checked_utc':datetime.now(timezone.utc).isoformat(),'source_commit':COMMIT,'source_recordings_claim':4,'source_people_claim':2,'admitted_event_records':0,'results':results}
(P/'sleepstudio_native_review.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'checked_files':len(results),'states':dict(Counter(x['status'] for x in results)),'headers':[x['edf']['labels'] for x in results if x.get('edf')],'annotation_texts':[x.get('annotation_text_counts') for x in results if x.get('annotation_text_counts')],'errors':[x.get('error') for x in results if x.get('error')]}))

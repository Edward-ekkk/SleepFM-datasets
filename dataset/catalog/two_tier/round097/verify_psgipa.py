"""Verify the publisher's EDF+ annotations against PhysioNet, without publishing subject data."""
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_CEILING
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json,sys
from zipfile import ZipFile
import requests

HERE=Path(__file__).resolve().parent
ROOT='https://physionet.org/files/psg-ipa/1.0.0/'
POSITIVES={'obstructive apnea','mixed apnea','central apnea','hypopnea','apnea','central hypopnea','obstructive hypopnea'}

def get(work,url,digest):
    f=work/digest
    assert len(digest)==64 and f.parent==work
    if f.exists():b=f.read_bytes()
    else:
        r=requests.get(url,timeout=(12,60))
        r.raise_for_status()
        b=r.content
    if sha256(b).hexdigest()!=digest:raise ValueError('Hash mismatch')
    if not f.exists():f.write_bytes(b)
    return b

def parse(b):
    assert int(b[252:256])==1 and b[256:272].strip()==b'EDF Annotations'
    nr=int(b[236:244])
    assert len(b)==512+2*nr*int(b[472:480]) and int(b[184:192])==512
    rows=[];ticks=[]
    for packet in b[512:].split(b'\0'):
        if not packet:continue
        head,*vals=packet.split(b'\x14')
        first,*duration=head.split(b'\x15')
        t=Decimal(first.decode())
        d=Decimal(duration[0].decode())if duration else Decimal(0)
        if not any(vals):ticks.append(t)
        for text in vals:
            if not text:continue
            label=text.decode('utf8').split('@@')[0]
            if label.lower() in POSITIVES or label in ('Lights off','Lights on'):
                rows.append((t,d,label))
    assert len(ticks)==nr
    return rows

def markers(a):
    m=[x[0]for label in ('Lights off','Lights on') for x in a if x[2]==label]
    assert len(m)==2 and m[1]>m[0]
    return m
def events(a,cut=Decimal(0)):
    return Counter((t-cut,t+d-cut,k)for t,d,k in a if k.lower() in POSITIVES)
def ticks(a):
    def ce(t):return int((t*32).to_integral_value(rounding=ROUND_CEILING))
    return {(ce(t),ce(e),k)for t,e,k in a}
def norm(s):return s.split('/')[-1].replace(' ','').replace('_','').lower()
def fingerprint(a):
    return sha256(json.dumps(sorted((str(t.normalize()),str(e.normalize()),k,n)for (t,e,k),n in a.items()),separators=(',',':')).encode()).hexdigest()
def run(work):
    if not __debug__:raise RuntimeError('Run without -O')
    work.mkdir(parents=True,exist_ok=True)
    rx={v['id']:v for v in json.loads((HERE/'receipts.json').read_bytes())}
    def take(k):return get(work,rx[k]['url'],rx[k]['sha256'])
    sums={v.split()[1].lstrip('*'):v.split()[0]for v in take('sums').decode().splitlines()if v.strip()}
    z=ZipFile(BytesIO(take('plos5')))
    assert sum(x.file_size for x in z.infolist())<60_000_000 and z.testzip()is None
    official={norm(k):k for k in sums if k.endswith('.edf')and '_scorer' in k}
    paper={norm(k):k for k in z.namelist() if k.endswith('.edf')}
    assert len(official)==len(paper)==480 and set(official)==set(paper)
    all_paper={k:sha256(z.read(x)).hexdigest()for k,x in paper.items()}
    assert len(set(all_paper.values()))==480
    catalog=HERE.parents[2]/'experiment_ready/additional_v1/all_records.jsonl'
    records={v['record_id']:v for v in map(json.loads,catalog.read_text('utf-8-sig').splitlines())if v['dataset_id']=='PSG_IPA'}
    view_log=[]
    grouped=defaultdict(list)
    for k,v in sorted(official.items()):
        task,_,mode,name=v.split('/')
        if task not in ('Resp_events','Limb_movements'):continue
        rid=name.split('_'+mode+'_')[0]
        a=parse(z.read(paper[k]))
        b=parse(get(work,ROOT+v,sums[v]))
        x,y=markers(a),markers(b)
        offset=x[0]-y[0]
        assert offset==x[1]-y[1]
        left=events(a,offset);right=events(b)
        raw=events(a)
        grouped[rid].append((right,offset,mode))
        view_log.append(dict(record=rid,mode=mode,official_path=v,original_path=paper[k],
            physionet_sha256=sums[v],journal_sha256=all_paper[k],shift_seconds=float(offset),
            published_events=sum(left.values()),official_events=sum(right.values()),
            raw_exact_overlap=sum((raw&right).values()),shifted_exact_overlap=sum((left&right).values()),
            same_with_multiplicities=left==right,same_unique_seconds=set(left)==set(right),
            same_sample_intervals=ticks(left)==ticks(right),official_events_sha256=fingerprint(right),
            journal_aligned_events_sha256=fingerprint(left)))
    assert len(grouped)==10 and len(view_log)==240
    nights=[]
    for rid,views in sorted(grouped.items()):
        assert Counter(mode for _,_,mode in views)=={'manual':12,'semiauto':12}
        offsets={o for _,o,_ in views}
        assert len(offsets)==1
        limb=rid.endswith('LimbMovements')
        task='Limb_movements'if limb else 'Resp_events'
        auto=f'{task}/Annotations/auto/{rid}_auto.edf'
        fixed=events(parse(get(work,ROOT+auto,sums[auto])))
        allviews=[a for a,_,_ in views]+[fixed]
        r=records[rid]
        assert r['source_signal_sha256']==sums[r['source_file']]
        assert r['input_geometry']['stride_seconds']==10 and r['input_geometry']['input_seconds']==80
        starts=range(900,int(r['duration_seconds'])-900-80+1,10)
        acc=r['strict_inference_windows']
        rec=dict(record=rid,subtract_seconds=float(next(iter(offsets))),auto_sha256=sums[auto],
            manual_and_assisted_distinct_event_sets=len({frozenset(events1)for events1,_,_ in views}),
            unique_event_sets_all_25=len({frozenset(a)for a in allviews}),
            distinct_32hz_sets_all_25=len({frozenset(ticks(a))for a in allviews}),
            min_rows=min(sum(a.values())for a in allviews),max_rows=max(sum(a.values())for a in allviews),
            waveform_sha256=r['source_signal_sha256'],candidate_contexts=len(starts),archived_input_windows=acc,
            input_coverage=acc/len(starts),passes_coverage=acc/len(starts)>=.8)
        if limb:
            assert r['references'][0]['reference']=='clinical_context'
            rec.update(unique_prefilled_events=len(views[0][0]),archived_supervised=r['references'][0]['supervised_windows'],
                archived_positive=r['references'][0]['class_counts'][1])
        nights.append(rec)
    report=dict(publication_edfs=len(paper),same_whole_file_hash=sum(all_paper[k]==sums[v] for k,v in official.items()),
        scored_file_pairs=len(view_log),exact_after_alignment=sum(x['same_with_multiplicities']for x in view_log),
        distinct_intervals_match=sum(x['same_unique_seconds']for x in view_log),
        equal_sample_sets=sum(x['same_sample_intervals']for x in view_log),
        raw_matching_rows=sum(x['raw_exact_overlap']for x in view_log),
        adjusted_matching_rows=sum(x['shifted_exact_overlap']for x in view_log),
        published_respiratory_rows=sum(x['published_events']for x in view_log),
        official_respiratory_rows=sum(x['official_events']for x in view_log),
        waveform_windows_source='experiment_ready/additional_v1/all_records.jsonl',
        registry_sha256=sha256(catalog.read_bytes()).hexdigest(),nights=nights,view_pairs=view_log)
    return report

if __name__=='__main__':
    (HERE/'psgipa.json').write_text(json.dumps(run(Path(sys.argv[1])),indent=2)+'\n',encoding='utf8',newline='\n')

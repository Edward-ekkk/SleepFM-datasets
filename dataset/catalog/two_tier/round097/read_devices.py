"""Read only anonymous aggregate results from the public sleep logs and range samples."""
from pathlib import Path
from collections import Counter, defaultdict
from datetime import date,datetime
from decimal import Decimal
from io import BytesIO
import csv,json,re,struct,sys,zlib
from zipfile import ZipFile
from hashlib import sha256,md5
import requests
import openpyxl
from openpyxl.utils.datetime import from_excel
from verify_psgipa import get,HERE

def normalize_date(x):
    if isinstance(x,(float,int)):return from_excel(x).date()
    if isinstance(x,datetime):return x.date()
    fields=[int(v)for v in re.findall('[0-9]+',x)]
    y,m,d=(fields[:3] if fields[0]>=2000 else [2025,*fields[:2]])
    return date(y,m,d)

def watch(data):
    doc=openpyxl.load_workbook(BytesIO(data),read_only=True,data_only=True)
    main,log=[list(s.values)for s in doc]
    blocks=[];groups=defaultdict(list)
    for i,row in enumerate(main[1:],1):
        if row[0] is not None:
            assert re.match('^P[0-9]{2}',row[1])
            day=normalize_date(row[0])
            item=dict(key=row[1][:3],devices={},multi_date='-\n' in str(row[0]))
            groups[day].append(item)
            blocks.append(item)
        device=str(row[4] or '')
        for name in ('优梦思','苹果','小米','三星','华为'):
            if device.startswith(name):
                has_clock=any(re.search(r'\d{1,2}[:：]\d\d',str(val))for val in row[5:])
                has_stage=i+1<len(main)and any(str(val).strip()in ('浅睡','清醒','深睡','快速眼动','核心睡眠','REM','快速动眼','深度睡眠')for val in main[i+1][5:])
                item['devices'][name]=item['devices'].get(name,False) or (has_clock and has_stage)
    codes=set(x['key']for x in blocks)
    monthdays=defaultdict(list)
    for day,items in groups.items():monthdays[day.strftime('%m%d')]+=items
    disposition={};matched=[];seen=set()
    for j,tag in enumerate(('included','device_off','eeg_quality','short','reference_stopped','samsung_data_loss','other','withdrawn')):
        days=[str(t[j]).strip().zfill(4) for t in log[1:] if t[j] is not None]
        keys=[k[-4:]for k in days]
        assert len(keys)==len(set(keys))and not set(keys)&seen
        seen.update(keys)
        disposition[tag]=dict(rows=len(days),unique_date_link=sum(len(monthdays[t])==1 for t in keys),
                             ambiguous=sum(len(monthdays[t])>1 for t in keys),unlinked=sum(not monthdays[t]for t in keys))
        if j==0:
            for t in days:
                day=datetime.strptime(t,'%Y%m%d').date()
                if len(groups.get(day,[]))==1:matched+=groups[day]
    per_person=defaultdict(Counter)
    for t in matched:per_person[t['key']].update({k:int(v)for k,v in t['devices'].items()})
    return dict(sheet_blocks=len(blocks),distinct_study_codes=len(codes),dates_with_multiple_blocks=sum(len(v)>1 for v in groups.values()),
        nightly_device_combinations=Counter('+'.join(sorted(k for k,v in t['devices'].items()if v))for t in matched),
        codes_with_each_watch_once_and_eeg_twice=sum(all(d[k]==1 for k in ('小米','华为','苹果','三星')) and d['优梦思']==2 for d in per_person.values()),
        two_date_cells=sum(z['multi_date']for z in blocks),classification=disposition,disposition_rows=sum(x['rows']for x in disposition.values()),
        matched_included=len(matched),matched_included_codes=len({x['key']for x in matched}),
        included_study_code_frequency=Counter(Counter(x['key']for x in matched).values()),
        devices_having_interval_and_stage={v:sum(t['devices'].get(v,False) for t in matched)for v in ('优梦思','三星','苹果','华为','小米')},
        all_five=sum(all(t['devices'].get(v,False)for v in ('优梦思','三星','苹果','华为','小米'))for t in matched),
        interpretation='A row with a time and a stage is not evidence of continuous coverage. Only unique date joins are used. No template-derived imputation.')

def artifacts(receipts,read):
    out=[]
    for site in ['nap','young_adult','older_adult']:
        def txt(ext):return read(next(k for k,v in receipts.items() if v['name']==site+'_'+ext+'.txt')).decode('utf-8-sig').splitlines()
        labels=txt('staging');channels=txt('bad_channels')
        marks=[(Decimal(a),Decimal(d),z)for a,d,z in csv.reader(t for t in txt('annotations')if t and not t.startswith('#'))]
        intervals=[]
        for a,d,_ in sorted(marks):
            assert d>=0
            a,b=max(Decimal(0),a),a+d
            if b<=a:continue
            if intervals and a<=intervals[-1][1]:intervals[-1][1]=max(b,intervals[-1][1])
            else:intervals.append([a,b])
        out.append(dict(group=site,bad_channel_names=len(set(channels)),mark_types=Counter(z for _,_,z in marks),
            negative_starts=sum(t<0 for t,_,_ in marks),merged_runs_after_zero=len(intervals),
            seconds_after_zero=float(sum(b-a for a,b in intervals)),stage_vector=Counter(labels)))
    return out

def extract(work):
    chunks={}
    for v in json.loads((HERE/'ranges.json').read_bytes()):
        f=work/v['sha256']
        if f.exists():data=f.read_bytes()
        else:
            headers={'Range':f"bytes={v['start']}-{v['end']}",'Accept-Encoding':'identity'}
            with requests.get(v['url'],headers=headers,stream=True,timeout=(10,65))as resp:
                if resp.status_code!=206 or resp.headers.get('Content-Range')!=f"bytes {v['start']}-{v['end']}/{v['total']}":raise ValueError('Unconfirmed range')
                data=resp.content
        assert len(data)==v['size'] and sha256(data).hexdigest()==v['sha256']
        if not f.exists():f.write_bytes(data)
        chunks[v['tag']]=(v['start'],data)
    offset,cd=chunks['directory']
    with ZipFile(BytesIO(cd+chunks['end'][1]))as archive:
        items=archive.infolist()
    result=[dict(stages={}),dict(stages={})]
    for t in items:
        if '/hypnograms/' in t.filename:part='scores'
        elif t.filename.endswith('align_output.txt'):part='align'
        elif t.filename.endswith('cgx.edf'):part='edf'+re.search('night([12])',t.filename)[1]
        else:continue
        start,data=chunks[part]
        i=offset+t.header_offset-start
        assert i>=0 and data[i:i+4]==b'PK\x03\x04' and t.compress_type==8
        n,m=struct.unpack_from('<HH',data,i+26)
        assert data[i+30:i+30+n].decode()==t.filename
        j=i+30+n+m
        payload=zlib.decompressobj(-15).decompress(data[j:j+t.compress_size],2**20)
        if not part.startswith('edf'):
            assert len(payload)==t.file_size and zlib.crc32(payload)==t.CRC
            if part=='align':
                assert b'drift' in payload
                continue
            night=int(re.search('night([12])',t.filename)[1])
            tag=t.filename.split('_')[-1].split('.')[0]
            vals=[int(v)for v in payload.splitlines() if v and not v.startswith(b'#')]
            assert set(vals)<=({0,1,2,3,4} if tag=='dreamento'else {1,2,3,4,5,6})
            result[night-1]['stages'][tag]=dict(epochs=len(vals),codes=Counter(vals))
        else:
            nchan=int(payload[252:256]);hdr=int(payload[184:192])
            assert hdr==256*(1+nchan)and len(payload)>=hdr
            n=int(payload[236:244]);sec=int(payload[244:252])
            labels=[payload[256+16*k:272+16*k].decode().strip()for k in range(nchan)]
            pos=256+216*nchan
            samples=[int(payload[pos+8*k:pos+8*(k+1)])for k in range(nchan)]
            assert t.file_size==hdr+2*n*sum(samples)
            result[int(part[-1])-1].update(header_seconds=n*sec,channels=dict(zip(labels,samples)),block_seconds=sec)
    for rec in result:
        assert len(rec['stages'])==3
        rec['trailing_seconds']={k:rec['header_seconds']-30*v['epochs']for k,v in rec['stages'].items()}
    return result

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Checks require assertions')
    work=Path(sys.argv[1]);work.mkdir(parents=True,exist_ok=True)
    rx={r['id']:r for r in json.loads((HERE/'receipts.json').read_bytes())}
    def take(k):
        v=rx[k];b=get(work,v['url'],v['sha256'])
        assert md5(b).hexdigest()==v['md5'].split(':')[-1]
        return b
    result=dict(watch=watch(take('watch0')),bad_eeg=artifacts(rx,take),two_clocks=extract(work))
    (HERE/'devices.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')

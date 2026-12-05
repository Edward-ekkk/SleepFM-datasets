"""Independent EDF fixed-header, RML clock, original digital waveform, and AHI grid checks.

Run with the source archive mounted. Print only aggregate results to stdout.
"""
from collections import Counter, defaultdict
import datetime as dt
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from fractions import Fraction
import sys

import numpy as np
from scipy.signal import resample_poly

BASE=Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')
DS=BASE/'staging/dataset'; OV=BASE/'overnight_20261205_0420'; NATIVE=OV/'athens_native/run'
MANUAL=BASE/'ahi_manual_20261205/athens/private_v3'; OBJECTS=BASE/'quarantine/PSG_AUDIO/objects'
MODES=('Pressure','Thermistor'); FIELDS=(16,80,8,8,8,8,8,80,8,32)
CONFIG={'Pressure':'CanFlow','Thermistor':'TFlow','SpO2':'SpO2','Effort THO':'THO','Effort ABD':'ABD'}


def read_json(p):return json.loads(p.read_bytes())


def header(path):
    with path.open('rb') as stream:
        fixed=stream.read(256);hbytes=int(fixed[184:192]);n=int(fixed[252:256]);d={}
        assert hbytes==256*(1+n)
        for idx,width in enumerate(FIELDS):d[idx]=[stream.read(width).decode('ascii',errors='replace').strip() for _ in range(n)]
    nr=int(fixed[236:244]);sec=float(fixed[244:252]);counts=np.array(d[8],dtype=int)
    assert hbytes+int(nr*2*counts.sum())==path.stat().st_size
    start=dt.datetime.strptime(fixed[168:184].decode(),'%d.%m.%y%H.%M.%S')
    mapping={}
    for key in CONFIG:
        candidates=[i for i,name in enumerate(d[0]) if (name=='Flow Patient' and d[1][i]==key if key in MODES else name==key)]
        i,=candidates;mapping[key]=i
    return d,nr,sec,counts,hbytes,start,mapping


def get_cache(row,reg,mode):
    rid=row['record_id']; pair=OV/'athens/paired'
    for p in [pair/'edge'/rid/mode,pair/'thermal'/rid,*[s/rid for s in sorted((BASE/'qc').glob('PSG_AUDIO*'))]]:
        if not (p/'native_validation.json').is_file():continue
        m=read_json(p/'native_validation.json')
        if m['flow_modality']!=mode or m['source_files']!=reg['source_files'] or m['audit_script_sha256']!=row['native_adapter']:continue
        if row['registered_flow']==mode and m['derived_payload_sha256']['signal_samples32.npy']!=row['native_cache_sha256']:continue
        return np.load(p/'signal_samples32.npy',mmap_mode='r'),np.load(p/'signal_valid32.npy',mmap_mode='r'),m
    raise AssertionError('No bound native sensor array')


def audit():
    roster=read_json(OV/'athens/roster.json')['records'];keys={s['batch'] for s in roster}
    registry={r['record_id']:r for key in keys for r in map(json.loads,(DS/'experiment_ready'/key/'registry.jsonl').read_bytes().splitlines())}
    # Deterministically sample at least one record from every adapter, all initially registered thermal records,
    # one record at the 10%, 50%, 90% quantiles of each sensor's valid-window counts, and any explicit timing-gap case.
    size={s['record_id']:{mode:read_json(NATIVE/'receipts'/s['record_id']/(mode+'.exposure.json'))['strict_signal_valid_windows'] for mode in MODES} for s in roster}
    chosen={next(r['record_id'] for r in roster if r['native_adapter']==variant) for variant in {r['native_adapter'] for r in roster}}
    chosen.update(r['record_id'] for r in roster if r['registered_flow']=='Thermistor' or 'timeline_gaps' in r['source_reference'])
    for mode in MODES:
        order=sorted(size,key=lambda rid:(size[rid][mode],rid));chosen.update(order[round((len(order)-1)*q)] for q in (.1,.5,.9))
    if '--headers-only' in sys.argv[1:]:chosen.clear()
    c=Counter();grids={s:Counter() for s in MODES};params=defaultdict(Counter);gap_seconds=[];sample=Counter();split=Counter();duties=[]
    for k,row in enumerate(roster):
        rid=row['record_id'];reg=registry[rid];files=reg['source_files'];rml,=[f for f in files if f['source_path'].lower().endswith('.rml')]
        xml=(OBJECTS/(rml['official_md5']+'.rml')).read_bytes();assert hashlib.md5(xml).hexdigest()==rml['official_md5'];doc=ET.fromstring(xml)
        session,=doc.findall('.//{*}Session');origin=dt.datetime.fromisoformat(session.findtext('{*}RecordingStart'));duration=int(session.findtext('{*}Duration'))
        ranges={dt.datetime.fromisoformat(s.findtext('{*}StartTime')):int(s.findtext('{*}Duration')) for s in session.findall('{*}Segments/{*}Segment')}
        cfg={int(s.get('EdfSignal')):s.findtext('{*}Label') for s in doc.findall('.//{*}ChannelConfig/{*}Channels/{*}Channel')}
        sources=[f for f in files if f['source_path'].lower().endswith('.edf')];assert len(sources)==len(ranges)
        all_starts=np.arange(900,duration-900-80+1,10);masks={};confirmed=[]
        source_events=sorted({(float(e.get('Start')),float(e.get('Duration')),e.get('Type')) for e in doc.findall('.//{*}Events/{*}Event') if e.get('Family')=='Respiratory' and e.get('Type') in {'ObstructiveApnea','CentralApnea','MixedApnea','Hypopnea'} and e.get('Machine') is None})
        src_on=np.array([r[0] for r in source_events]);src_end=np.array([r[0]+r[1] for r in source_events]);source_stages=[(float(s.get('Start')),s.get('Type')) for s in doc.findall('.//{*}UserStaging/{*}NeuroAdultAASMStaging/{*}Stage')]
        if source_stages[0][0]>0:source_stages.insert(0,(0,'Unknown'))
        edges=np.array([x for x,_ in source_stages]+[duration]);sleep=np.array([s in {'NonREM1','NonREM2','NonREM3','REM'} for _,s in source_stages]);known=np.array([s not in {'Unknown','NotScored','Unscored'} for _,s in source_stages]);c['raw_manual_events']+=len(src_on)
        for mode in MODES:
            with np.load(MANUAL/(rid+'_'+mode+'.npz')) as d,np.load(NATIVE/'private'/rid/(mode+'.plan.npz')) as plan:
                valid=plan['valid'];assert np.array_equal(d['starts'],all_starts[valid]);assert np.array_equal(src_on,d['onsets']) and np.array_equal(src_end,d['ends'])
                assert np.array_equal(d['edges'],edges) and np.array_equal(d['stage_sleep'],sleep) and np.array_equal(d['stage_known'],known)
                # Integrate from source RML intervals independently using offsets of all 10 one-second cells.
                starts=d['starts'];center=starts[:,None]+40+np.arange(10)+.5
                assert np.all(np.diff(edges)>0) and np.all(edges==np.rint(edges))
                idx=np.searchsorted(edges,center,side='right')-1
                assert np.array_equal(sleep[idx].sum(axis=1),d['manual_s']) and np.array_equal(known[idx].sum(axis=1),d['known_s'])
                masks[mode]=valid;confirmed.append(bool(d['fixed']))
                grids[mode]['checked_centers']+=len(starts)
        assert len(set(confirmed))==1
        for key, mask in masks.items():
            other='Thermistor' if key=='Pressure' else 'Pressure'
            grids[key]['eligible_own_only_all270']+=int(np.sum(mask & ~masks[other]));grids[key]['geometric_all270']+=len(mask)
            if confirmed[0]:
                grids[key]['eligible_own_only_fixed249']+=int(np.sum(mask & ~masks[other]));grids[key]['eligible_fixed249']+=int(mask.sum())
        if confirmed[0]:c['fixed_nights']+=1
        if rid in chosen:
            caches={m:get_cache(row,reg,m) for m in MODES};sample['records']+=1
            for m in MODES:
                x,mask,mdata=caches[m];assert x.shape==(4,duration*32)
                joint=np.all(mask & np.isfinite(x),axis=0); valid1=joint.reshape(duration,32).all(1)
                prefix=np.r_[0,np.cumsum(~valid1)]
                assert np.array_equal(prefix[all_starts+80]==prefix[all_starts],masks[m]);sample['whole_view_signal_qc_plans']+=1
                if m==row['registered_flow']:
                    with np.load(DS/reg['signal_path']) as z:y=z['x']
                else:y=np.load(NATIVE/'private'/rid/(m+'.npy'),mmap_mode='r')
                joint[:900*32]=False;joint[-900*32:]=False
                for j in range(4):
                    if j==1:expected=np.clip(x[j].astype('f8')/100,0,1).astype('f4')
                    else:
                        vals=x[j,joint].astype('f8');beta=vals.mean() if len(vals) else 0;ns=max(2,int(.95*len(vals)));cent=np.abs(vals-beta);keep=vals[np.argsort(cent,kind='stable')[:ns]]
                        mean=keep.mean() if len(keep) else 0;std=max(keep.std(ddof=1),1e-6) if len(keep)>1 else 1
                        expected=((x[j].astype('f8')-mean)/std).astype('f4')
                    expected[~mask[j]]=np.nan;assert np.array_equal(expected,y[j],equal_nan=True)
                    sample['verified_normalized_channel_samples']+=int(len(expected))
        segments=[]
        for entry in sources:
            p=OBJECTS/(entry['official_md5']+'.edf');d,nr,sec,counts,header_bytes,start,mapping=header(p)
            segment_secs=nr*sec;assert segment_secs==ranges.pop(start) and start>=origin
            offset=(start-origin).total_seconds();assert offset==int(offset);offset=int(offset)
            segments.append((offset,int(segment_secs)));c['original_edf_headers']+=1
            assert all(cfg[idx]==CONFIG[key] for key,idx in mapping.items())
            for key,idx in mapping.items():
                params[key][str((d[1][idx],d[2][idx],*tuple(d[col][idx] for col in (3,4,5,6)),counts[idx]/sec))]+=1
            if rid not in chosen:continue
            sample['source_segments']+=1
            with p.open('rb') as stream:
                h=hashlib.md5()
                for chunk in iter(lambda:stream.read(4194304),b''):h.update(chunk)
                assert h.hexdigest()==entry['official_md5']
            mm=np.memmap(p,mode='r',dtype='<i2',offset=header_bytes,shape=(nr,int(counts.sum())));beg=np.r_[0,np.cumsum(counts)]
            for key,i in mapping.items():
                raw=mm[:,beg[i]:beg[i+1]].reshape(-1);lo,hi,dlo,dhi=[float(d[col][i]) for col in (3,4,5,6)]
                phys=lo+(raw.astype('f8')-dlo)*(hi-lo)/(dhi-dlo);fs=Fraction(int(counts[i]),1)/Fraction(str(sec));ratio=32/fs
                expected=(phys[(np.arange(int(segment_secs)*32)*fs.numerator)//(32*fs.denominator)] if key=='SpO2' else resample_poly(phys,ratio.numerator,ratio.denominator)).astype('f4')
                j={'Pressure':0,'Thermistor':0,'SpO2':1,'Effort THO':2,'Effort ABD':3}[key]
                for view in (MODES if j else (key,)):
                    array,_,info=caches[view];start32=offset*32;end32=start32+len(expected)
                    md=next(ch for seg,group in zip(info['segments'],info['channels_by_segment']) if seg['offset_seconds']==offset for ch in group if ch['canonical_channel']==['Flow','SpO2','Thor','Abdo'][j]);assert hashlib.sha256(raw.astype('<i2').tobytes()).hexdigest()==md['digital_int16_sha256']
                    assert np.array_equal(expected,array[j,start32:end32]);sample['verified_native_to_32hz_values']+=len(expected);sample['raw_channel_hashes_including_shared_views']+=1
        assert not ranges;segments.sort();prev=0;gap=0
        for at,dur in segments:
            assert at>=prev;gap+=at-prev;prev=at+dur
        assert prev<=duration;gap+=duration-prev;gap_seconds.append(gap);duties.append((duration-gap)/duration);split[len(segments)]+=1;c['raw_nights']+=1;c['RML_seconds']+=duration;c['gap_seconds']+=gap
        if k%40==0:print('records checked',k+1,file=sys.stderr,flush=True)
    assert c['raw_nights']==270 and c['fixed_nights']==249
    return dict(source_scope='V3 270 raw PSG records, no patient identifiers or raw signal exported',counts=dict(c),
           segments_per_record=dict(split),n_with_disk_gap=int(np.count_nonzero(gap_seconds)),lowest_disk_duty=float(min(duties)),
           header_fields='transducer, unit, physical min/max, digital min/max, Hz',channel_header_profiles={k:dict(v) for k,v in params.items()},
           independent_grid={k:dict(v) for k,v in grids.items()},raw_waveform_sample=dict(sample),
           sampling='all originally registered thermal, first per adapter, any documented internal gap, and per-sensor 10th/50th/90th percentile of strict valid-window counts')


if __name__=='__main__':print(json.dumps(audit(),indent=2))

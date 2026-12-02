"""Inspect APSAA native quartet and manual clocks without admitting any record.

Only reads numeric CSV and ZIP members. Original signals and annotations stay
in the private research cache because the publisher prohibits redistribution.
"""
from pathlib import Path
from decimal import Decimal
from collections import Counter
import argparse,csv,hashlib,io,json,math,re,zipfile
import numpy as np

URL='https://zenodo.org/records/14096541'
EXPECTED_MD5='44420c64647f6b7d898d3e84ff48e910'
EXPECTED_BYTES=3927427834
CHANNELS=[('Flow','Flow_EG',50),('SpO2','SpO2_EG',3),('Thor','Thorax_EG',50),('Abdo','Abdomen_EG',50)]
POS={'Obstructive Apnea','Central Apnea','Mixed Apnea','Hypopnea'}
VOCAB=POS|{'Snore','No Effort','Desaturation'}

def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,value):p.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf8')
def elapsed(value):
    assert re.fullmatch(r'\d{2}:\d{2}:\d{2}',value), 'UNRECOGNIZED_NATIVE_TIME'
    h,m,s=map(int,value.split(':'));assert h<24 and m<60 and s<60
    return Decimal(h*3600+m*60+s)

def inspect(rid,read):
    source=[];channels=[];arrays={};holds=[]
    for canonical,name,rate in CHANNELS:
        member=f'{rid}/{rid}_{name}.csv';b=read(member)
        assert b.splitlines()[0].decode('utf-8-sig')=='Signal','SIGNAL_COLUMN_CHANGED'
        x=np.loadtxt(io.BytesIO(b),skiprows=1,ndmin=1,dtype=np.float64)
        assert x.ndim==1 and len(x)>0,'SIGNAL_NOT_ONE_VECTOR'
        good=np.isfinite(x)
        if canonical=='SpO2':good&=(x>1)&(x<=100)
        finite=x[np.isfinite(x)]
        source.append(dict(member=member,bytes=len(b),sha256=sha(b)))
        channels.append(dict(canonical_channel=canonical,source_channel=name,native_fs_hz=rate,
          native_samples=len(x),source_duration_seconds=len(x)/rate,native_valid_samples=int(good.sum()),
          native_float64_sha256=sha(x.astype('<f8').tobytes()),nonfinite_samples=int((~np.isfinite(x)).sum()),
          minimum=float(finite.min()) if finite.size else None,maximum=float(finite.max()) if finite.size else None,
          constant=not finite.size or float(finite.std())<1e-12,
          longest_constant_run_samples=int(np.diff(np.r_[0,np.flatnonzero(np.diff(x)!=0)+1,len(x)]).max()),
          physical_unit='percent' if canonical=='SpO2' else 'not supplied by CSV export',
          ADC_rails_available=False))
        arrays[canonical]=x
    lengths=[c['native_samples'] for c in channels if c['native_fs_hz']==50]
    if len(set(lengths))!=1:holds.append('RESPIRATORY_CHANNEL_LENGTH_MISMATCH')
    durations=[Decimal(c['native_samples'])/Decimal(c['native_fs_hz']) for c in channels]
    if max(durations)-min(durations)>Decimal(1)/Decimal(3):holds.append('CHANNEL_DURATION_DIFF_EXCEEDS_ONE_SPO2_SAMPLE')
    common=min(durations);duration=int(common)
    if duration<=1880:holds.append('INSUFFICIENT_CURRENT_RETAINED_DURATION')
    if any(c['constant'] for c in channels):holds.append('CONSTANT_NATIVE_CHANNEL')
    member=f'{rid}/{rid}_Annotations.csv';b=read(member);source.append(dict(member=member,bytes=len(b),sha256=sha(b)))
    reader=csv.DictReader(io.StringIO(b.decode('utf-8-sig')))
    assert reader.fieldnames==['Event_Name','Start_Time','Duration'],'ANNOTATION_SCHEMA_CHANGED'
    events=[];outside=[];starts=[]
    for row_number,row in enumerate(reader,2):
        kind=row['Event_Name'];start=elapsed(row['Start_Time']);length=Decimal(row['Duration']);end=start+length
        assert length.is_finite() and length>0,'INVALID_EVENT_DURATION'
        assert kind in VOCAB,'UNMAPPED_NATIVE_EVENT:'+kind
        e=dict(source_row=row_number,native_type=kind,onset_decimal_seconds=str(start),
          duration_decimal_seconds=str(length),end_decimal_seconds=str(end),positive=kind in POS,
          exclude_from_supervision=kind=='No Effort' or (kind in POS and length<5))
        events.append(e);starts.append(start)
        if start<0 or end>common:
            outside.append(e|dict(excess_after_common_seconds=str(max(Decimal(0),end-common)),
              intersects_CURRENT_retained_clock=bool(end>900 and start<duration-900)))
    relevant_outside=[e for e in outside if e['positive'] or e['native_type']=='No Effort']
    if relevant_outside:holds.append('RESPIRATORY_REFERENCE_OUTSIDE_COMMON_SIGNAL_CLOCK_REVIEW_REQUIRED')
    if not any(e['positive'] for e in events):holds.append('NO_NATIVE_RESPIRATORY_POSITIVE_EVENTS')
    duplicate_pairs=[]
    for i,a in enumerate(channels):
        for bb in channels[i+1:]:
            if a['native_float64_sha256']==bb['native_float64_sha256']:
                duplicate_pairs.append([a['canonical_channel'],bb['canonical_channel']])
    if duplicate_pairs:holds.append('DUPLICATE_NATIVE_CHANNEL_VECTORS')
    result=dict(dataset_id='APSAA',record_id=rid,status='HOLD_NATIVE_REVIEW' if holds else 'NATIVE_PREFLIGHT_PASS_NOT_ADMITTED',
      hold_reasons=holds,source_url=URL,source_files=source,channels=channels,
      duration_seconds=duration,common_source_duration_decimal_seconds=str(common),
      channel_duration_spread_decimal_seconds=str(max(durations)-min(durations)),
      discarded_fractional_tail_decimal_seconds=str(common-duration),
      source_time_origin='Publisher synchronized CSV sample0 and elapsed Start_Time; no additional synchronization performed',
      original_pre_export_clock_available=False,event_start_resolution_seconds=1,
      native_event_types=dict(Counter(e['native_type'] for e in events)),native_positive_events=sum(e['positive'] for e in events),
      events_outside_common_clock=outside,events_in_source_order=all(a<=bb for a,bb in zip(starts,starts[1:])),
      source_event_offsets_changed=False,intra_record_identical_channel_pairs=duplicate_pairs,
      current_window_math_checked=False,cross_dataset_dedup_complete=False,
      manual_sleep_reference_ready=False,whole_night_official_AHI_verified=False,
      raw_or_transformed_payload_publication_permitted=False,experiment_ready=False)
    return result,events

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--archive',type=Path);g.add_argument('--pilot-dir',type=Path)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();assert 'experiment_ready' not in out.parts;out.mkdir(parents=True,exist_ok=True)
    z=None;archive_proof=None
    if a.archive:
        m=hashlib.md5();h=hashlib.sha256();size=0
        with a.archive.open('rb') as f:
            for b in iter(lambda:f.read(8*1024*1024),b''):m.update(b);h.update(b);size+=len(b)
        assert size==EXPECTED_BYTES and m.hexdigest()==EXPECTED_MD5,'OFFICIAL_ARCHIVE_INTEGRITY_FAILED'
        z=zipfile.ZipFile(a.archive);names=z.namelist();assert len(set(names))==len(names)
        assert z.testzip() is None,'ARCHIVE_CRC_FAILURE'
        read=z.read;ids=sorted({n.split('/')[0] for n in names if n.endswith('_Annotations.csv')});assert len(ids)==32
        archive_proof=dict(bytes=size,official_MD5_verified=True,sha256=h.hexdigest(),all_members_CRC_verified=True)
    else:
        proof=json.loads((a.pilot_dir/'roots_and_pilot_private.json').read_text())
        verified={f['member']:f for f in proof['files']}
        def read(name):
            b=(a.pilot_dir/name.replace('/','__')).read_bytes();v=verified[name]
            assert v['full_member_CRC_verified'] and len(b)==v['bytes'] and sha(b)==v['sha256']
            return b
        ids=['20210919A']
    rates=list(csv.DictReader(io.StringIO(read('Polygraph_Sampling_Rates.csv').decode('utf-8-sig'))))
    assert len(rates)==1 and all(int(rates[0][name])==fs for _,name,fs in CHANNELS)
    root_proof=[dict(member=name,bytes=len(read(name)),sha256=sha(read(name))) for name in ['README.txt','Polygraph_Sampling_Rates.csv']]
    results=[]
    for rid in ids:
        result,events=inspect(rid,read);result['native_auditor_sha256']=sha(Path(__file__).read_bytes())
        record_out=out/rid;record_out.mkdir(exist_ok=True)
        (record_out/'native_intervals.private.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events))
        result['native_intervals_sha256']=sha((record_out/'native_intervals.private.jsonl').read_bytes())
        write(record_out/'native_preflight.json',result)
        results.append(result)
        print(json.dumps({k:result[k] for k in ['record_id','status','duration_seconds','native_positive_events','hold_reasons']}),flush=True)
    write(out/'native_preflight_summary.json',dict(status='NATIVE_PREFLIGHT_ONLY_NOT_ADMITTED',records=len(results),
      source_url=URL,archive=archive_proof,root_files=root_proof,counts=dict(Counter(r['status'] for r in results)),
      aggregate_event_vocabulary=dict(sum((Counter(r['native_event_types']) for r in results),Counter())),
      raw_or_transformed_payload_publication_permitted=False,admitted_event_records=0))
    if z:z.close()

if __name__=='__main__':main()

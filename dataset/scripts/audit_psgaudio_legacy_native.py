"""Verify a complete PSG-Audio V1/V2 original using the established native audit.

Checks full publisher MD5s, all hourly EDF/RML segment clocks, independent EDF
decoding, explicit thermistor identity, device channel-failure intervals and
manual-reference event coverage. Writes quarantine arrays only; never admits.
Absolute dates, patient fields, device serials and raw RML are not exported.
"""
from pathlib import Path, PurePosixPath
from decimal import Decimal, ROUND_CEILING
from collections import Counter
import argparse,datetime as dt,hashlib,json,math,sys,xml.etree.ElementTree as ET
import numpy as np
import pyedflib

POS={'ObstructiveApnea','CentralApnea','MixedApnea','Hypopnea','ObstructiveHypopnea','CentralHypopnea','Apnea'}
OTHER={'RERA','CheyneStokesRespiration','PeriodicRespiration'}
STAGE={'Wake':0,'NonREM1':1,'NonREM2':1,'NonREM3':1,'REM':1,'Unknown':-1,'Unscored':-1,'NotScored':-1}


def ceil(v,fs):return int((Decimal(str(v))*Decimal(str(fs))).to_integral_value(rounding=ROUND_CEILING))


def use_channel_failure(channel,start,end,total,respiratory_indices):
    """Keep all input-channel checks; tolerate one observed unused-channel edge.

    Legacy1030 contains an EEG channel2 failure ending one second past the
    session. It cannot mask a TimeBase input and is retained separately as
    excluded source metadata. Never clip input-channel or respiratory events.
    """
    assert 0<=start<=end,'INVALID_CHANNEL_FAILURE_INTERVAL'
    if end<=total:return True
    assert (channel not in respiratory_indices and start<=total and
            end<=total+1),'CHANNEL_FAILURE_INTERVAL_OUTSIDE_RECORD'
    return False


def verified_object(root,row):
    md5=row['official_md5'].lower();p=root/'objects'/(md5+PurePosixPath(row['path']).suffix.lower())
    assert p.stat().st_size==row['bytes'],'SOURCE_SIZE_MISMATCH'
    m,s=hashlib.md5(),hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):m.update(b);s.update(b)
    assert m.hexdigest()==md5,'OFFICIAL_MD5_MISMATCH'
    return p,{'source_path':row['path'],'official_md5':md5,'sha256':s.hexdigest(),'bytes':row['bytes']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['root','manifest','output','reference-code']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--record',required=True)
    p.add_argument('--source-version',choices=['V1','V2'],default='V2')
    p.add_argument('--flow-modality',choices=['Thermistor','Pressure'],default='Thermistor')
    a=p.parse_args();out=a.output.resolve();assert 'experiment_ready' not in out.parts
    out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(a.reference_code/'dataset'))
    from experiment_ready.remaining_v1.build_sources import edf_layout,resample
    rows=[json.loads(l) for l in a.manifest.read_text().splitlines() if l.strip()]
    edfs=sorted([r for r in rows if r['path'].startswith('/'+a.source_version+'/APNEA_EDF/'+a.record+'/') and r['path'].endswith('.edf')],key=lambda r:r['path'])
    manuals=[r for r in rows if r['path']=='/'+a.source_version+'/APNEA_RML/'+a.record+'.rml']
    assert edfs and len(manuals)==1,'ORIGINAL_REFERENCE_AMBIGUOUS_OR_MISSING'
    source=[];rml,proof=verified_object(a.root,manuals[0]);source.append(proof)
    root=ET.parse(rml).getroot();ns={'n':root.tag.split('}')[0][1:]};sessions=root.findall('.//n:Session',ns);assert len(sessions)==1
    session=sessions[0];origin=dt.datetime.fromisoformat(session.findtext('n:RecordingStart',namespaces=ns));total=int(session.findtext('n:Duration',namespaces=ns))
    segments=session.findall('n:Segments/n:Segment',ns);assert len(segments)==len(edfs)
    config={int(c.get('EdfSignal')):c.findtext('n:Label',namespaces=ns) for c in root.findall('.//n:ChannelConfig/n:Channels/n:Channel',ns)}
    respiratory_indices={i for i,label in config.items() if label in {'TFlow','CanFlow','SpO2','THO','ABD'}}
    events=root.findall('.//n:ScoringData/n:Events/n:Event',ns)
    failures=[];excluded_non_input_failures=[];intervals=[]
    for e in events:
        family,kind=e.get('Family'),e.get('Type');start=Decimal(e.get('Start'));duration=Decimal(e.get('Duration'));end=start+duration
        if kind=='ChannelFail':
            assert family=='User' and e.get('Machine')=='true','UNVERIFIED_CHANNEL_FAILURE_METADATA'
            c=e.find('n:ChannelFail',ns);assert c is not None;channel=int(c.get('EdfSignal'));assert channel in config
            item={'onset':str(start),'end':str(end),'original_channel_index':channel,'original_channel_label':config[channel]}
            if use_channel_failure(channel,start,end,total,respiratory_indices):failures.append(item)
            else:excluded_non_input_failures.append(dict(item,reason='unused_channel_end_overrun_at_most_one_second'))
        if family=='Respiratory':
            assert kind in POS|OTHER,'UNMAPPED_RESPIRATORY_TYPE:'+kind
            assert 0<=start<end<=total,'RESPIRATORY_INTERVAL_OUTSIDE_RECORD'
            auto=e.get('Machine','false').lower()=='true'
            intervals.append({'native_type':kind,'onset_decimal_seconds':str(start),'end_decimal_seconds':str(end),
              'duration_decimal_seconds':str(duration),'start_sample32':ceil(start,32),'end_sample32':ceil(end,32),
              'positive':kind in POS and not auto,'source_marked_machine':auto,
              'exclude_from_supervision':auto or kind in OTHER-{'RERA'} or (kind in POS and duration<5)})
    staging=root.findall('.//n:UserStaging/n:NeuroAdultAASMStaging',ns);assert len(staging)==1
    changes=[(Decimal(e.get('Start')),e.get('Type')) for e in staging[0].findall('n:Stage',ns)]
    assert changes and all(0<=s<total and kind in STAGE for s,kind in changes)
    assert all(changes[i][0]<changes[i+1][0] for i in range(len(changes)-1))
    known=np.zeros(total*32,bool);positive=np.zeros(total*32,np.uint8)
    for i,(start,kind) in enumerate(changes):
        end=changes[i+1][0] if i+1<len(changes) else Decimal(total)
        known[ceil(start,32):ceil(end,32)]=STAGE[kind]>=0
    for e in intervals:
        sl=slice(e['start_sample32'],e['end_sample32'])
        if e['positive']:positive[sl]=1
        if e['exclude_from_supervision']:known[sl]=False
    xs=[];gs=[];clock=[];channels=[];offset=0
    for j,(entry,segment) in enumerate(zip(edfs,segments)):
        edf,proof=verified_object(a.root,entry);source.append(proof)
        head,nr,record_sec,fields,counts,mm=edf_layout(edf);duration=nr*record_sec
        seg_start=dt.datetime.fromisoformat(segment.findtext('n:StartTime',namespaces=ns));seg_duration=Decimal(segment.findtext('n:Duration',namespaces=ns))
        edf_start=dt.datetime.strptime(head[168:184].decode(),'%d.%m.%y%H.%M.%S')
        assert edf_start==seg_start and (seg_start-origin).total_seconds()==offset
        assert duration==seg_duration and duration==int(duration),'EDF_RML_SEGMENT_DURATION_MISMATCH'
        flow=[i for i,label in enumerate(fields[0]) if label=='Flow Patient' and fields[1][i].lower()==a.flow_modality.lower()]
        assert len(flow)==1,'EXPLICIT_UNIQUE_FLOW_TRANSDUCER_REQUIRED'
        indices=[flow[0]]
        for label in ['SpO2','Effort THO','Effort ABD']:
            found=[i for i,v in enumerate(fields[0]) if v==label];assert len(found)==1;indices.append(found[0])
        flow_config={'Thermistor':'TFlow','Pressure':'CanFlow'}[a.flow_modality]
        assert [config.get(i) for i in indices]==[flow_config,'SpO2','THO','ABD'],'RML_ORIGINAL_TO_RELEASED_CHANNEL_INDEX_MISMATCH'
        n=int(duration)*32;starts=np.cumsum([0]+counts);sx=[];sv=[];sch=[]
        with pyedflib.EdfReader(str(edf)) as independent:
            for canonical,i in zip(['Flow','SpO2','Thor','Abdo'],indices):
                raw=np.asarray(mm[:,starts[i]:starts[i+1]]).reshape(-1);pmin,pmax,dmin,dmax=[float(fields[k][i]) for k in [3,4,5,6]]
                assert dmax>dmin and pmax>pmin;fs=counts[i]/record_sec
                v=(raw.astype(np.float64)-dmin)*(pmax-pmin)/(dmax-dmin)+pmin
                good=np.isfinite(v)
                if canonical=='SpO2':assert fields[2][i]=='%';good&=(v>1)&(v<=100)
                else:good&=(raw!=dmin)&(raw!=dmax)
                np.testing.assert_allclose(independent.readSignal(i,0,min(len(v),2000)),v[:2000],rtol=1e-10,atol=1e-10)
                for failure in failures:
                    if failure['original_channel_index']!=i:continue
                    lo=max(0,ceil(Decimal(failure['onset'])-offset,fs));hi=min(len(v),ceil(Decimal(failure['end'])-offset,fs))
                    if hi>lo:good[lo:hi]=False
                y,g,method=resample(v,good,fs,n,oxygen=canonical=='SpO2');sx.append(y);sv.append(g)
                sch.append({'canonical_channel':canonical,'source_channel':fields[0][i],'source_index':i,'transducer':fields[1][i],
                  'unit':fields[2][i],'native_fs_hz':fs,'native_samples':len(v),'native_invalid_samples':int((~good).sum()),
                  'digital_int16_sha256':hashlib.sha256(np.asarray(raw,dtype='<i2').tobytes()).hexdigest(),'resampling':method})
        xs.append(np.stack(sx));gs.append(np.stack(sv));channels.append(sch)
        clock.append({'segment':j+1,'offset_seconds':offset,'duration_seconds':duration,'EDF_RML_absolute_start_equal':True});offset+=int(duration)
    assert offset==total
    x=np.concatenate(xs,axis=1);good=np.concatenate(gs,axis=1);assert x.shape==good.shape==(4,total*32)
    np.save(out/'signal_samples32.npy',x,allow_pickle=False);np.save(out/'signal_valid32.npy',good,allow_pickle=False)
    np.savez_compressed(out/'event_masks32.npz',positive=positive,known=known)
    (out/'native_intervals.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in intervals))
    result={'status':'NATIVE_PILOT_PASS_NOT_ADMITTED','record_id':a.record,'duration_seconds':total,'segments':clock,'channels_by_segment':channels,
      'source_files':source,'all_official_MD5_and_sizes_pass':True,'all_segment_clocks_exact_contiguous':True,
      'independent_pyedflib_probe_pass':True,'flow_modality':a.flow_modality,'manual_reference':'original_APNEA_RML',
      'automatically_cleaned_RML_used_as_gold':False,'native_positive_events':sum(e['positive'] for e in intervals),
      'respiratory_event_types':dict(Counter(e['native_type'] for e in intervals)),'device_channel_failure_intervals':failures,
      'excluded_non_input_channel_failure_metadata':excluded_non_input_failures,
      'NotScored_stage_maps_to_unknown':True,
      'source_manual_stage_changes':len(changes),'stage_labels_used_only_for_supervision_coverage':True,
      'CURRENT_window_math_checked':False,'cross_dataset_waveform_dedup_complete':False,'experiment_ready':False}
    result['derived_payload_sha256']={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in
      ['signal_samples32.npy','signal_valid32.npy','event_masks32.npz','native_intervals.jsonl']}
    result['official_source_version']=a.source_version
    result['audit_script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (out/'native_validation.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result[k] for k in ['status','record_id','duration_seconds','native_positive_events','experiment_ready']}),flush=True)


if __name__=='__main__':main()

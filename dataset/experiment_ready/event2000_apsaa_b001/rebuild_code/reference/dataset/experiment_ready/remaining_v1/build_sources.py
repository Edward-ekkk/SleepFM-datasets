"""Recheck five remaining four-channel candidate cohorts from immutable source data.

The other five cohorts and non-four-channel Apnea-ECG records are reviewed in
the complete inventory. No source pickle or downloaded executable is executed.
"""
from pathlib import Path
from decimal import Decimal,ROUND_CEILING
from fractions import Fraction
from collections import Counter
import argparse,csv,datetime as dt,hashlib,json,math,sys
import numpy as np
import h5py
from scipy.signal import resample_poly
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import rows,sha,make_targets,CHANNELS
from experiment_ready.additional_v1.build_sources import save_signal,dump,dump_rows

PROTOCOL='remaining_native_window_v1'
DOMAIN={'OSASUD':'adult_stroke_nasal_pressure_1s_labels','neonatal_robin':'neonatal_nasal_pressure_author_clock',
        'pediatric_psg9':'pediatric_thermal_signal_only','RICHSLEEP':'adult_unspecified_airflow_signal_only','APNEA_ECG':'adult_thermal_minute_label_source_signal_only'}


def digest_array(v,dtype='<f4'):return hashlib.sha256(np.asarray(v,dtype=dtype).tobytes()).hexdigest()


def resample(values,good,fs,n,oxygen=False):
    values=np.asarray(values,np.float64);good=np.asarray(good,bool)
    rate=Fraction(str(fs));assert len(values)>=math.ceil(n*float(rate)/32)
    if oxygen:
        ix=np.arange(n,dtype=np.int64)*rate.numerator//(32*rate.denominator)
        return values[ix].astype(np.float32),good[ix],'native_sample_zero_order_hold'
    ratio=Fraction(32,1)/rate;up,down=ratio.numerator,ratio.denominator
    if up==down:return values[:n].astype(np.float32),good[:n],'none'
    y=resample_poly(values,up,down)[:n]
    # The ones kernel covers the same complete finite FIR support as the default
    # polyphase filter; no bad native sample can leak into an accepted context.
    invalid=resample_poly((~good).astype(np.float64),up,down,window=np.ones(20*max(up,down)+1))[:n]>0
    invalid[:64]=True;invalid[-64:]=True
    valid=(~invalid)&np.isfinite(y)
    return y.astype(np.float32),valid,'polyphase_full_default_FIR_support_invalidated'


def base_record(ds,rid,duration,modality,source_url,license):
    return {'dataset_id':ds,'record_id':rid,'person_group_id':ds+':'+rid,'required_domain':DOMAIN[ds],
       'source_duration_seconds':float(duration),'duration_seconds':math.floor(duration),'discarded_fractional_tail_seconds':float(duration-math.floor(duration)),
       'flow_modality':modality,'source_url':source_url,'license':license,'references':[],
       'event_clock_ready':False,'manual_sleep_clock_ready':False,'independent_participant_identity_verified':False,
       'manual_sleep_reference_ready':False,'whole_night_official_AHI_verified':False}


def finish(out,cache,r,x,valid,positive=None,known=None,reference=None,events=None):
    starts=save_signal(out,cache,r,x,valid)
    r['protocol']=PROTOCOL
    joint=valid.all(axis=0)&np.isfinite(x).all(axis=0);joint[:900*32]=False;joint[-900*32:]=False
    constant=[CHANNELS[k] for k in range(4) if not joint.any() or np.std(x[k,joint],dtype=np.float64)<1e-12]
    r['constant_valid_retained_channels']=constant;r['four_channel_ready']=bool(r['four_channel_ready'] and not constant)
    plans={'input_starts_seconds':starts}
    if positive is not None:
        assert known.dtype==bool and known.shape==positive.shape
        known1=known.reshape(-1,32).all(axis=1)
        target=make_targets(starts,positive,known1,np.full(x.shape[1]//32,-1,np.int8),precise_unknown_samples=~known)
        plans.update({'v0_'+k:v for k,v in target.items() if k!='input_starts_seconds'})
        y=target['respiratory_target']
        r['references']=[{'reference':reference,'array_prefix':'v0_','can_supervise_after_admission':True,
          'supervised_windows':int((y>=0).sum()),'class_counts':[int((y==i).sum()) for i in [0,1]],
          'event_known_scope':r['event_known_scope'],'automatic_is_gold_standard':False,
          'manual_sleep_role':'unavailable; no sleep/TST labels supplied'}]
        r['event_clock_ready']=True
    p=out/'plans'/r['dataset_id']/(r['record_id']+'.npz');p.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(p,**plans);r.update(plan_path=p.relative_to(out.parents[1]).as_posix(),plan_sha256=sha(p))
    if events is not None:
        ep=out/'source_intervals'/r['dataset_id']/(r['record_id']+'.jsonl');dump_rows(ep,events)
        r.update(source_intervals_path=ep.relative_to(out.parents[1]).as_posix(),source_intervals_sha256=sha(ep))
    print(json.dumps({'dataset':r['dataset_id'],'record':r['record_id'],'strict_windows':len(starts),'supervision_candidate':bool(r['references']),'valid_constants':constant}),flush=True)
    return r


def edf_layout(path):
    with path.open('rb') as f:head=f.read(256);hb=int(head[184:192]);ns=int(head[252:256]);b=f.read(hb-256)
    assert not head[192:236].strip().startswith(b'EDF+D'),'DISCONTINUOUS_EDF_NOT_ADMITTED'
    nr=int(head[236:244]);seconds=float(head[244:252]);assert hb==256+256*ns
    fields=[];off=0
    for width in [16,80,8,8,8,8,8,80,8,32]:
        fields.append([b[off+i*width:off+(i+1)*width].decode('latin1').strip() for i in range(ns)]);off+=width*ns
    counts=[int(v) for v in fields[8]];assert path.stat().st_size==hb+2*nr*sum(counts)
    return head,nr,seconds,fields,counts,np.memmap(path,dtype='<i2',mode='r',offset=hb,shape=(nr,sum(counts)))


def edf_four(path,mapping,qc,*,author_scale=1,spo_factor=1):
    head,nr,seconds,f,counts,mm=edf_layout(path);duration=nr*seconds*author_scale;n=math.floor(duration)*32;offset=np.cumsum([0]+counts)
    x=[];valid=[];channels=[]
    for canonical in CHANNELS:
        name=mapping[canonical];i=f[0].index(name);raw=np.asarray(mm[:,offset[i]:offset[i+1]]).reshape(-1)
        pmin,pmax,dmin,dmax=[float(f[k][i]) for k in [3,4,5,6]];assert dmax>dmin and pmax>pmin
        fs=counts[i]/seconds/author_scale
        c=next(c for c in qc if c['name']==name);dh=digest_array(raw,'<i4')
        assert dh==c['digital_samples_sha256'] and len(raw)==c['samples']
        physical=(raw.astype(np.float64)-dmin)*(pmax-pmin)/(dmax-dmin)+pmin
        if canonical=='SpO2':physical*=spo_factor
        good=np.isfinite(physical)
        if canonical=='SpO2':good&=(physical>0)&(physical<=100)
        else:good&=(raw!=dmin)&(raw!=dmax)
        v,g,method=resample(physical,good,fs,n,oxygen=canonical=='SpO2');x.append(v);valid.append(g)
        channels.append({'canonical_channel':canonical,'source_channel':name,'native_fs_hz':fs,'source_header_fs_hz':counts[i]/seconds,
          'source_unit':f[2][i],'physical_to_percent_factor':spo_factor if canonical=='SpO2' else 1,
          'native_digital_int32_sha256':dh,'native_samples':len(raw),'native_invalid_samples':int((~good).sum()),'resampling':method})
    return np.stack(x),np.stack(valid),channels,duration,head


def osasud(acq,out,cache):
    dataset=out.parents[1];catalog=rows(dataset/'catalog/records_OSASUD.jsonl');maps={r['patient']:r for r in rows(dataset/'catalog/OSASUD_publication_map.jsonl')};result=[]
    for src in catalog:
        pid=src['patient'];p=dataset/src['path'];assert sha(p)==src['sha256']==maps[pid]['publication_sha256']
        with h5py.File(p,'r') as h:
            time=h['time_since_record_start_ns'][:];assert np.array_equal(time,np.arange(len(time),dtype=np.int64)*10**9)
            n=len(time)*32;x=[];valid=[];channels=[]
            for canonical,name,fs in [('Flow','PSG_Flow',20),('SpO2','SpO2_',1),('Thor','PSG_Thorax',10),('Abdo','PSG_Abdomen',10)]:
                if canonical=='SpO2':v=h['scalar/'+name][:];good=h['scalar_valid/'+name][:]&np.isfinite(v)&(v>0)&(v<=100)
                else:
                    v=h['waveforms/'+name+'/values'][:].ravel();good=h['waveforms/'+name+'/valid'][:].ravel()&np.isfinite(v)
                    assert int(h['waveforms/'+name].attrs['modal_samples_per_one_second_row'])==fs
                assert len(v)==len(time)*fs
                a,g,method=resample(v,good,fs,n,oxygen=canonical=='SpO2');x.append(a);valid.append(g)
                channels.append({'canonical_channel':canonical,'source_channel':name,'native_fs_hz':fs,'native_samples':len(v),
                  'native_float32_sha256':digest_array(v),'native_invalid_samples':int((~good).sum()),'resampling':method})
            labels=h['labels/event'].asstr()[:];allowed={'NONE','HYPOPNEA','APNEA-OBSTRUCTIVE','APNEA-CENTRAL','APNEA-MIXED'}
            assert set(labels)<=allowed and dict(Counter(labels))==src['source_event_counts']
            positive=np.repeat(labels!='NONE',32).astype(np.uint8);known=np.ones(n,bool)
            assert np.array_equal(h['project_event_auxiliary/event_subtype_1s'][:]>0,labels!='NONE')
        r=base_record('OSASUD','patient_'+pid,len(time),'nasal_pressure','https://doi.org/10.6084/m9.figshare.19214289.v1','CC0-1.0')
        r.update(channels=channels,source_signal_sha256=sha(p),source_bytes=p.stat().st_size,source_format='deidentified numeric native HDF5, verified from source pickle by restricted nonexecuting decoder',
          source_signal_origin='published co-registered one-second row axis; all four vectors and expert event bin share the row',
          source_signal_qc='native nonfinite/masks and SpO2 outside (0,100]; full resampling FIR support; no unverified device saturation code invented',
          source_label_resolution_seconds=1,source_event_counts=dict(Counter(labels)),event_known_scope='all observed expert one-second bins; no sleep-stage restriction is possible',
          label_definition='Each native one-second bin is an interval [t,t+1). Repeating to32Hz preserves bin resolution; no subsecond event onset claim.',
          manual_sleep_hold_reasons=['sleep_stage_and_TST_not_supplied'])
        # Run-length export preserves every native label transition without retaining absolute calendar dates.
        edges=np.r_[0,np.flatnonzero(labels[1:]!=labels[:-1])+1,len(labels)]
        events=[{'start_sample32':int(a*32),'end_sample32':int(b*32),'native_type':str(labels[a]),'positive':bool(labels[a]!='NONE'),'known':True} for a,b in zip(edges[:-1],edges[1:])]
        result.append(finish(out,cache,r,np.stack(x),np.stack(valid),positive,known,'expert_native_1s_bins',events))
    return result


def neonatal_intervals(path,head,n):
    date=head[168:176].decode();time=head[176:184].decode();d,m,y=map(int,date.split('.'));hh,mm,ss=map(int,time.split('.'))
    origin=dt.datetime(1900+y if y>=85 else 2000+y,m,d,hh,mm,ss)
    records=[]
    with path.open(encoding='utf-8-sig',newline='') as f:
        for line,row in enumerate(csv.DictReader(f,delimiter='\t'),2):
            delta=dt.datetime.fromisoformat(row['timestamp'])-origin
            start=Decimal(delta.days*86400+delta.seconds)+Decimal(delta.microseconds)/Decimal(1000000);length=Decimal(row['duration']);end=start+length
            assert length>=0 and 0<=start<=end<=Decimal(n)/32
            records.append({'source_row':line,'onset_decimal_seconds':str(start),'duration_decimal_seconds':str(length),
                'start_sample32':int((start*32).to_integral_value(rounding=ROUND_CEILING)),'end_sample32':int((end*32).to_integral_value(rounding=ROUND_CEILING)),
                'native_type':row['type'],'positive':row['type'].startswith(('APNEA-','HYPOPNEA-')),'shorter_than_current_five_seconds':bool(row['type'].startswith(('APNEA-','HYPOPNEA-')) and length<5)})
    return records


def edfs(acq,out,cache,ds):
    catalog=rows(acq/'catalog'/('records_'+ds+'.jsonl'));result=[]
    richhash={r['record_id']:r for r in rows(acq/'qc/RICHSLEEP_source_edf_file_hashes.jsonl')} if ds=='RICHSLEEP' else None
    for src in catalog:
        rid=src['record_id'];p=acq/(src.get('source_edf_relative_path') or src['path']);digest=sha(p)
        expected=src['source_edf']['sha256'] if ds!='RICHSLEEP' else richhash[rid]['sha256']
        assert digest==expected
        mapping=src.get('four_channel_mapping') or src['four_channel_map'];qc=src.get('signal_qc',src)['channels']
        scale=10 if ds=='neonatal_robin' else 1;factor=100 if ds=='pediatric_psg9' else 1
        x,valid,channels,duration,head=edf_four(p,mapping,qc,author_scale=scale,spo_factor=factor)
        r=base_record(ds,rid,duration,'nasal_pressure' if ds=='neonatal_robin' else 'thermal' if ds=='pediatric_psg9' else 'unspecified_airflow',src['source_url'],'CC-BY-4.0')
        r.update(channels=channels,source_signal_sha256=digest,source_bytes=p.stat().st_size,source_format='EDF16',
          source_signal_origin='continuous EDF sample0 with explicit author rates' if scale==10 else 'continuous EDF sample0; labels never used to align input channels',
          source_signal_qc='respiratory exact digital rails and nonfinite excluded, SpO2 outside(0,100] excluded; full FIR support propagated')
        if ds=='neonatal_robin':
            assert duration==src['timebase_review']['author_protocol_duration_seconds']
            label=p.with_name('annotations'+rid.removeprefix('robin')+'.txt');assert sha(label)==src['source_labels']['sha256']
            events=neonatal_intervals(label,head,x.shape[1]);assert Counter(e['native_type'] for e in events)==Counter(src['label_counts'])
            positive=np.zeros(x.shape[1],np.uint8);known=np.zeros(x.shape[1],bool)
            start=[e['start_sample32'] for e in events if e['native_type']=='ANALYSIS-START'];stop=[e['start_sample32'] for e in events if e['native_type']=='ANALYSIS-STOP']
            assert len(start)==len(stop)==1 and start[0]<stop[0];known[start[0]:stop[0]]=True
            for e in events:
                a,b=e['start_sample32'],e['end_sample32']
                if e['positive']:positive[a:b]=1
                if e['native_type'] in ['ACTIVITY-MOVE','SIGNAL-ARTIFACT','SIGNAL-QUALITY-LOW'] or e['shorter_than_current_five_seconds']:known[a:b]=False
            r.update(author_rate_override_factor=10,author_rate_evidence_url='https://github.com/mackelab/neonatal_apnea_prediction/blob/main/src/neonatal_utils.py',
              author_code_blob_sha='d47c6491a6266d9210867a663f73804b70dc4c4c',source_annotation_sha256=sha(label),
              event_known_scope='inside author ANALYSIS; movement, artifact, low-quality and native events shorter than5s are unknown at target intersection',
              label_definition='Source decimal [onset,onset+duration) intervals projected to32Hz; not author code inclusive200Hz round implementation; no adult10s event filter.',
              native_short_events_preserved_and_excluded_from_supervised_centers=sum(e['shorter_than_current_five_seconds'] for e in events),
              manual_sleep_hold_reasons=['sleep_stage_and_TST_not_supplied'])
            result.append(finish(out,cache,r,x,valid,positive,known,'native_intervals_excluding_sub5s_centers',events))
        else:
            if ds=='pediatric_psg9':
                xdf=acq/src['source_xdf_relative_path'];assert sha(xdf)==src['source_xdf']['sha256']
                r.update(source_annotation_sha256=sha(xdf),label_hold_reasons=['OpenXDF_clock_to_EDF_export_correction_unconfirmed','observed_SyncDelta_not_certified_error_bound'],
                     observed_sync_delta_max_seconds=max([abs(a['sync_delta_seconds']) for a in src['label_qc']['sync_markers']] or [0]),
                     native_stage_scheme=src['primary_stage_scheme'],spo2_factor100_verified_in_source_montage=True)
            else:r.update(label_hold_reasons=['no_respiratory_event_truth','hypnogram_origin_and_duration_unresolved'],flow_sensor_not_independently_identified=True)
            result.append(finish(out,cache,r,x,valid))
    return result


def apnea(acq,out,cache):
    raw=acq/'raw/APNEA_ECG';catalog=rows(acq/'catalog/records_APNEA_ECG.jsonl')
    checked={r['file_name']:r for r in rows(acq/'qc/APNEA_ECG_file_integrity.jsonl')};result=[]
    for src in catalog:
        if not src['paired_respiration']:continue
        rid=src['record_id'];view=src['paired_respiration']['four_signal_view'];p=raw/(view+'.dat');head=raw/(view+'.hea')
        assert sha(p)==checked[p.name]['sha256'] and sha(head)==checked[head.name]['sha256']
        lines=head.read_text().splitlines();parts=lines[0].split();ns,fs,count=int(parts[1]),int(parts[2]),int(parts[3]);assert ns==4 and fs==100
        data=np.fromfile(p,dtype='<i2').reshape(-1,4);assert len(data)==count
        labels=[l.split()[-1] for l in lines[1:5]];duration=count/fs;n=math.floor(duration)*32;x=[];valid=[];channels=[]
        for canonical,name in [('Flow','Resp N'),('SpO2','SpO2'),('Thor','Resp C'),('Abdo','Resp A')]:
            i=labels.index(name.split()[-1]) if name=='SpO2' else next(i for i,l in enumerate(lines[1:5]) if l.endswith(name))
            cols=lines[i+1].split();assert cols[1]=='16';gain=float(cols[2]);baseline=int(cols[4]);value=data[:,i]
            assert (int(value.sum(dtype=np.int64))&65535)==(int(cols[6])&65535)
            v=(value.astype(np.float64)-baseline)/gain;good=(value!=-32768)&np.isfinite(v)
            good&=((v>0)&(v<=100)) if canonical=='SpO2' else (value!=32767)
            y,g,method=resample(v,good,fs,n,oxygen=canonical=='SpO2');x.append(y);valid.append(g)
            channels.append({'canonical_channel':canonical,'source_channel':name,'native_fs_hz':fs,'native_samples':len(v),
              'native_digital_int32_sha256':digest_array(value,'<i4'),'native_invalid_samples':int((~good).sum()),'WFDB_checksum_verified':True,'resampling':method})
        r=base_record('APNEA_ECG',rid,duration,'thermal',src['source_url'],'ODC-By-1.0')
        r.update(channels=channels,source_signal_sha256=sha(p),source_bytes=p.stat().st_size,source_header_sha256=sha(head),source_format='WFDB native16 respiratory companion',
          source_signal_origin='four-lead companion common sample0; use actual available duration, never virtual ECG tail padding',
          source_signal_qc='WFDB missing sentinel and respiratory positive ADC rail; SpO2 percent(0,100]; full FIR support',
          label_hold_reasons=['only_minute_presence_labels_no_event_onset_duration','minute_labels_cannot_define_current10s_scalar_truth'],
          source_label_resolution_seconds=60,original_challenge_split=src['original_challenge_split'],
          person_group_id=src['conservative_leakage_group_id'],native_spo2_percent_interpretation='PhysioNet documented oxygen saturation; WFDB generic defaultunit not voltage conversion')
        result.append(finish(out,cache,r,np.stack(x),np.stack(valid)))
    assert len(result)==8;return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--acquisition-root',type=Path,required=True)
    names=['OSASUD','neonatal_robin','pediatric_psg9','RICHSLEEP','APNEA_ECG'];p.add_argument('--cohort',choices=['all']+names,default='all');a=p.parse_args()
    acq=a.acquisition_root.resolve();out=Path(__file__).resolve().parent;private=acq/'qc/remaining_v1';cache=private/'native';cache.mkdir(parents=True,exist_ok=True)
    combined=[]
    for ds in names:
        target=private/(ds+'_source_records.local.jsonl')
        if a.cohort in ['all',ds]:
            result=osasud(acq,out,cache) if ds=='OSASUD' else apnea(acq,out,cache) if ds=='APNEA_ECG' else edfs(acq,out,cache,ds)
            dump_rows(target,result)
        if target.exists():combined.extend(rows(target))
    public=[{k:v for k,v in r.items() if k not in ['native_cache_path','native_cache_sha256']} for r in combined]
    dump_rows(private/'source_records.local.jsonl',combined);dump_rows(out/'source_records.jsonl',public)
    dump(out/'evidence/source_summary.json',{'status':'SOURCE_AUDIT_COMPLETE_NOT_ADMITTED','records':len(public),
      'by_dataset':dict(Counter(r['dataset_id'] for r in public)),'four_channel_candidates':sum(r['four_channel_ready'] for r in public),
      'source_labels_not_upgraded_in_resolution':True,'source_files_modified':False,'training_started':False})


if __name__=='__main__':main()

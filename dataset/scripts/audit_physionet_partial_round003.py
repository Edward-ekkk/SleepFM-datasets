"""Audit fixed PhysioNet pilots at original sample rates, not model-resampled rates."""
import collections,hashlib,json,sys
from pathlib import Path
import numpy as np
import pyedflib
from partial_signal_readers import NativeEdf,read_wfdb16
from sleep_edf_partial_reader import read_sleep_edf_partial
from stage_two_tier_payloads import REPO,dump,sha

CACHE=REPO/'private_cache/two_tier_round003';OUT=REPO/'dataset/catalog/two_tier/round003'

def audit_cebs():
    sys.path.insert(0,str(REPO/'private_cache/reader_dependencies'))
    import wfdb
    results=[]
    for record in ['b001','m018','p020']:
        r=read_wfdb16(CACHE/'cebsdb'/record,require_initial_sample=False);v=r['signals'];digital=r['digital'];n=len(v);fs=r['sampling_hz']
        assert r['columns']==['I','II','RESP','SCG'] and fs==5000
        errors=[]
        for start in [0,n//2,n-256]:
            other=wfdb.rdrecord(str(CACHE/'cebsdb'/record),sampfrom=start,sampto=start+256,physical=True)
            assert np.array_equal(np.isfinite(other.p_signal),np.isfinite(v[start:start+256]))
            errors.append(float(np.nanmax(np.abs(other.p_signal-v[start:start+256]))))
        assert max(errors)<1e-10
        beats=wfdb.rdann(str(CACHE/'cebsdb'/record),'atr')
        assert len(beats.sample)>0 and np.all(np.diff(beats.sample)>0) and beats.sample[0]>=0 and beats.sample[-1]<n
        rows=[]
        for i,name in enumerate(r['columns']):
            x=v[:,i];d=digital[:,i]
            rows.append({'label':name,'units':r['units'][i],'digital_sha256':hashlib.sha256(d.astype('<i2').tobytes()).hexdigest(),'finite_fraction':float(np.isfinite(x).mean()),'digital_min_fraction':float(np.mean(d==-32768)),'digital_max_fraction':float(np.mean(d==32767)),'range_physical':[float(np.nanmin(x)),float(np.nanmax(x))]})
        quality=None
        if record=='m018':
            quality=[]
            # Check the author-reported ECG-II contact issue; no respiratory fault inferred.
            for a,b in [(30*60,34*60),(34*60,38*60),(38*60,42*60)]:
                x=v[int(a*fs):int(b*fs),1];d=digital[int(a*fs):int(b*fs),1]
                quality.append({'start_seconds':a,'end_seconds':b,'ecg_II_std_mV':float(np.nanstd(x)),'ecg_II_finite_fraction':float(np.isfinite(x).mean()),'ecg_II_digital_max_fraction':float(np.mean(d==32767))})
        results.append({'record':record,'author_subject_id':int(record[1:]),'phase':record[0],'samples':n,'sampling_hz':fs,'record_duration_seconds':n/fs,'byte_extent_and_all_channel_checksums_pass':True,'header_initial_sample_mismatches':r['initial_sample_mismatches'],'independent_WFDB_version':wfdb.__version__,'independent_WFDB_max_error':max(errors),'heartbeat_annotation_count':len(beats.sample),'heartbeat_symbols':dict(collections.Counter(beats.symbol)),'heartbeat_axis_in_bounds_monotonic':True,'signals':rows,'reported_ecg_contact_issue_diagnostic':quality,'respiratory_apnea_events':None,'apnea_supervision_windows':0,'timebase_training_ready':False})
    hashes=collections.defaultdict(list)
    for r in results:
        for c in r['signals']:hashes[(c['label'],c['digital_sha256'])].append(r['record'])
    dump(OUT/'CEBSDB_native_audit.json',{'status':'THREE_NATIVE_RECORDS_PARTIAL_ONLY','records':results,'exact_channel_duplicate_groups':[v for v in hashes.values() if len(v)>1],'full_training_dedup_completed':False,'atr_files_are_heartbeat_annotations_not_apnea':True,'strict_training_nights_added':0})
    print(json.dumps({'CEBSDB':len(results),'durations':[r['record_duration_seconds'] for r in results]}),flush=True)

def audit_sleep():
    records=[]
    for rid in ['SC4001E0','SC4401E0','SC4822G0']:
        p=CACHE/'sleep-edfx/sleep-cassette'/(rid+'-PSG.edf');hyp=list(p.parent.glob(rid[:6]+'*-Hypnogram.edf'));assert len(hyp)==1
        r=read_sleep_edf_partial(p,hyp[0]);channels=[]
        with NativeEdf(p) as native,pyedflib.EdfReader(str(p)) as other:
            for i,label in enumerate(native.labels):
                info=native.info(label);digital=native.read(label,digital=True);physical=native.read(label)
                errors=[]
                for start in [0,len(physical)//2,len(physical)-256]:
                    part=other.readSignal(i,start=start,n=256);errors.append(float(np.max(np.abs(physical[start:start+256]-part))))
                assert max(errors)<1e-7
                channels.append({**info,'sample_count':len(physical),'finite_fraction':float(np.isfinite(physical).mean()),'digital_sha256':hashlib.sha256(digital.astype('<i2').tobytes()).hexdigest(),'digital_min_fraction':float(np.mean(digital==info['dmin'])),'digital_max_fraction':float(np.mean(digital==info['dmax'])),'independent_pyedflib_max_error':max(errors)})
        duration=r['record_duration_seconds'];bylabel=collections.defaultdict(float);outside=[];last=0
        for stage in r['manual_sleep_stage_annotations']:
            a=stage['onset'];b=a+stage['duration'];assert a>=last and b>a;last=b
            bylabel[stage['label']]+=max(0,min(duration,b)-max(0,a))
            if a<0 or b>duration:outside.append(stage)
        records.append({'record':rid,'record_duration_seconds':duration,'start_datetime':r['start_datetime'],'channels':channels,'hypnogram':hyp[0].name,'same_start_datetime_verified':True,'raw_stage_annotation_rows':len(r['manual_sleep_stage_annotations']),'stage_seconds_intersection_with_recording':dict(bylabel),'source_annotations_outside_psg_preserved':outside,'native_respiration_hz':r['sampling_hz'],'apnea_event_truth':None,'apnea_supervision_windows':0,'timebase_training_ready':False})
    dump(OUT/'SLEEP_EDF_native_audit.json',{'status':'THREE_NATIVE_PSG_STAGE_PAIRS_PARTIAL_ONLY','records':records,'full_training_dedup_completed':False,'strict_training_nights_added':0,'no_missing_bandwidth_recovered_by_upsampling':True})
    print(json.dumps({'SLEEP_EDF':len(records),'native_respiration_hz':[r['native_respiration_hz'] for r in records]}),flush=True)

def main():
    manifest=json.loads((OUT/'DOWNLOAD_MANIFEST.json').read_text('utf8'));assert not manifest['errors']
    for f in manifest['files']:
        p=CACHE/f['path'];assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
    audit_cebs();audit_sleep()

if __name__=='__main__':main()

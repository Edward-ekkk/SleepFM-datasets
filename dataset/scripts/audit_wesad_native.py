"""Verify complete acquired chest respiration and paired E4 streams on native clocks."""
import collections, hashlib, json
import numpy as np
from stage_two_tier_payloads import REPO, dump, sha
from wesad_native_reader import read_wesad_respiration,read_wesad_e4,read_wesad_protocol


def main():
    out=REPO/'dataset/catalog/two_tier/round019'
    manifest=json.loads((out/'WESAD_download_manifest.json').read_text('utf8'))
    records=[];duplicates=collections.defaultdict(list)
    for f in manifest['files']:
        if not f['member'].endswith('_respiban.txt'):continue
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];subject=p.parent.name
        raw=read_wesad_respiration(p);v=raw['respiration_adc'];seq=raw['sequence'];fs=raw['nominal_sampling_hz']
        # Independently tokenize every native row and compare the original sequence/respiration.
        pos=raw['header_sensor_names'].index('RESPIRATION')+2;index=0;direct_hash=hashlib.sha256()
        with p.open(encoding='utf-8-sig') as handle:
            for line in handle:
                if not line.strip() or line.startswith('#'):continue
                columns=line.split()
                if len(columns)!=10:raise ValueError('Native row has unexpected field count')
                original_seq=int(columns[0]);original_value=int(columns[pos])
                if seq[index]!=original_seq or v[index]!=original_value:raise ValueError('Independent native parser disagrees')
                direct_hash.update(original_value.to_bytes(8,'little',signed=True));index+=1
        assert index==len(v)
        digest=hashlib.sha256(v.astype('<i8').tobytes()).hexdigest();assert direct_hash.hexdigest()==digest
        duplicates[digest].append(subject)
        edf=p.with_name(subject+'_E4_Data.zip')
        em=next(x for x in manifest['files'] if x['member'].endswith('/'+edf.name));assert sha(edf)==em['sha256']
        e4=read_wesad_e4(edf);protocol=read_wesad_protocol(p.with_name(subject+'_quest.csv'))
        assert all(0<=r['start_seconds_from_chest_recording']<r['end_seconds_from_chest_recording']<=len(v)/fs for r in protocol['intervals'])
        edges=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)];j=int(np.argmax(np.diff(edges)))
        wrist=[]
        for name,s in e4['signals'].items():
            values=s['values'];finite=np.isfinite(values)
            wrist.append({'channel':name,'samples':len(values),'columns':values.shape[1],
                          'sampling_hz':s['sampling_hz'],'start_unix_seconds':s['start_unix_seconds'],
                          'nominal_duration_seconds':len(values)/s['sampling_hz'],'finite_fraction':float(finite.mean()),
                          'min':float(values[finite].min()) if finite.any() else None,'max':float(values[finite].max()) if finite.any() else None,
                          'values_sha256':hashlib.sha256(values.astype('<f8').tobytes()).hexdigest()})
        record={'subject':subject,'file_sha256':f['sha256'],'respiration_samples':len(v),
                'nominal_sampling_hz':fs,'nominal_duration_seconds':len(v)/fs,
                'sequence_start':int(seq[0]),'sequence_end':int(seq[-1]),'sequence_nonunit_steps':int(np.sum(np.diff(seq)!=1)),
                'raw_ADC_min':int(v.min()),'raw_ADC_max':int(v.max()),'outside_16bit_ADC_range':int(np.sum((v<0)|(v>65535))),
                'at_ADC_rails':int(np.sum((v==0)|(v==65535))),
                'longest_equal_value_run_samples':int(edges[j+1]-edges[j]),'longest_equal_value_run_nominal_seconds':float((edges[j+1]-edges[j])/fs),
                'values_sha256':digest,'independent_complete_native_row_comparison':True,
                'author_relative_percent_min':float(raw['respiration_relative_percent'].min()),'author_relative_percent_max':float(raw['respiration_relative_percent'].max()),
                'header_date_time_without_established_timezone':raw['recording_date_and_time_as_declared'],
                'measured_per_sample_clock_available':False,'E4_signals':wrist,'protocol':protocol,
                'chest_wrist_synchronization_verified':False,'clinical_event_windows':0,
                'temperature_attachment_issue_in_author_notes':subject in ['S2','S17'],
                'temperature_issue_not_assigned_to_respiration':True}
        records.append(record);print(json.dumps({'subject':subject,'respiration_samples':len(v),'nominal_duration_seconds':len(v)/fs,'sequence_nonunit_steps':record['sequence_nonunit_steps'],'E4_streams':len(wrist)}),flush=True)
    dump(out/'WESAD_native_audit.json',{'status':'COMPLETE_ACQUIRED_NATIVE_RESPIRATION_PARTIAL_ONLY','records':records,
         'participants_acquired':len(records),'same_respiration_value_duplicate_groups':[x for x in duplicates.values() if len(x)>1],
         'full_training_dedup_completed':False,'strict_training_nights_added':0,'new_TimeBase_evaluations':0,
         'pickle_files_downloaded_or_executed':False,'complete_eight_chest_channels_numerically_audited':False,
         'sequence_continuity_does_not_establish_measured_sampling_clock':True})


if __name__=='__main__':main()

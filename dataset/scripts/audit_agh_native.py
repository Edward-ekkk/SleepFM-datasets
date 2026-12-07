"""Audit published resistance/depth and derived motion without clinical label promotion."""
import argparse
import csv
import hashlib
import io
import json
from datetime import datetime,timezone
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from agh_native_reader import read_signal,read_protocol

OUT=REPO/'dataset/catalog/two_tier/round029';CACHE=REPO/'private_cache/two_tier_round029/AGH'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--all',action='store_true');args=parser.parse_args()
    manifest_name='AGH_full_manifest.json' if args.all else 'AGH_pilot_manifest.json'
    manifest=json.loads((OUT/manifest_name).read_text('utf8'));assert not manifest['holds']
    records=manifest['selected_records'];file_audits=[];loaded={}
    for f in manifest['files']:
        path=REPO/f['cache_path'];assert sha(path)==f['sha256']
        source=read_signal(path);loaded[f['filename']]=source
        text=path.read_text('utf-8-sig');rows=csv.reader(io.StringIO(text));next(rows)
        independent=np.array([[float(x) if x.strip() else float('nan') for x in row] for row in rows])
        assert np.array_equal(independent,source['source_matrix'],equal_nan=True)
        matrix=source['source_matrix'];t=source['native_time_seconds'];dt=np.diff(t)
        assert np.isfinite(t).all() and np.all(dt>0)
        item={'filename':f['filename'],'kind':source['kind'],'rows':len(t),
              'complete_csv_independent_decode_equal':True,
              'all_finite_values':bool(np.isfinite(matrix).all()),
              'column_missing_counts':{k:int((~np.isfinite(v)).sum()) for k,v in source['columns'].items()},
              'native_first_time':float(t[0]),'native_last_time':float(t[-1]),
              'first_last_span_seconds':float(t[-1]-t[0]),
              'median_native_interval_seconds':float(np.median(dt)),
              'min_native_interval_seconds':float(dt.min()),'max_native_interval_seconds':float(dt.max()),
              'nonpositive_time_steps':int((dt<=0).sum()),
              'whole_source_numeric_sha256':hashlib.sha256(np.asarray(matrix,dtype='<f8').tobytes()).hexdigest(),
              'signal_ranges':{k:[float(np.nanmin(v)),float(np.nanmax(v))] for k,v in source['columns'].items() if k not in ['Time_s','TimeUnix_s','Elapsed_s']},
              'signal_value_hashes':{k:hashlib.sha256(np.asarray(v,dtype='<f8').tobytes()).hexdigest()
                                     for k,v in source['columns'].items() if k in ['Resistance_kOhm','OpticalFlow','Distance_mm']}}
        if source['kind']=='belt':
            item.update(nominal_sampling_hz=15.625,
                        native_sample_period_matches_064=bool(np.allclose(dt,.064,rtol=0,atol=1e-8)),
                        duration_N_times_declared_period_seconds=len(t)*.064,
                        zero_reference_RR_samples=int((source['columns']['RespiratoryRate_bpm']==0).sum()),
                        RR_zero_is_author_set_during_protocol_hold=True)
            assert item['native_sample_period_matches_064']
        else:
            elapsed=source['columns']['Elapsed_s'];relative_native=t-t[0]
            item.update(camera_unix_start_as_UTC=datetime.fromtimestamp(float(t[0]),timezone.utc).isoformat(),
                        elapsed_first_seconds=float(elapsed[0]),elapsed_last_seconds=float(elapsed[-1]),
                        max_elapsed_vs_unix_increment_difference_seconds=float(np.max(np.abs((elapsed-elapsed[0])-relative_native))),
                        device_flag_unique_values=np.unique(source['columns']['IsApnea']).tolist(),
                        device_flag_true_rows=int((source['columns']['IsApnea']==1).sum()),
                        source_video_frames_not_released=True)
        file_audits.append(item)
    sessions=[]
    for rec in records:
        pid=rec['participant_id'];mod=rec['modality'];date=rec['sensor_date']
        name=f'RR_Belt_{pid}_{mod.title()}_{date}.csv';belt=loaded[name]
        assert len(belt['native_time_seconds'])==int(rec['belt_n_records'])*int(rec['belt_samples_per_record'])
        phase=read_protocol(CACHE/'03_protocol-phases.csv',pid,mod)['source_row']
        lo,hi=float(phase['apnea_start_s']),float(phase['apnea_stop_s'])
        t=belt['native_time_seconds'];zero=belt['columns']['RespiratoryRate_bpm']==0
        edges=np.diff(np.r_[False,zero,False].astype(np.int8));runs=list(zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1)))
        aa,bb=max(runs,key=lambda pair:pair[1]-pair[0]);bounds=[float(t[aa]),float(t[bb-1]+.064)]
        first_last_zero=[float(t[aa]),float(t[bb-1])]
        camera_names=[n for n,s in loaded.items() if s['kind']==mod and n.endswith(f'_{pid}_{date}.csv')]
        expected_camera_n=3 if mod=='rgb' else 1;assert len(camera_names)==expected_camera_n
        for n in camera_names:
            method=n.split('_')[2] if mod=='rgb' else 'Tof'
            assert len(loaded[n]['native_time_seconds'])==int(float(rec['sensor_n_samples_'+method]))
        cameras=[loaded[n] for n in camera_names]
        same_clock=all(np.array_equal(cameras[0]['native_time_seconds'],s['native_time_seconds']) for s in cameras[1:])
        same_lengths=len({len(s['native_time_seconds']) for s in cameras})==1
        max_clock_diff=max((float(np.max(np.abs(cameras[0]['native_time_seconds']-s['native_time_seconds']))) for s in cameras[1:]),default=0.0) if same_lengths else None
        sessions.append({'participant_id':pid,'modality':mod,'belt_rows':len(t),
                         'belt_span_seconds':float(t[-1]-t[0]),'camera_files':camera_names,
                         'camera_versions_share_identical_unix_axis':same_clock,
                         'camera_versions_same_sample_count':same_lengths,
                         'max_camera_version_unix_difference_from_first_seconds':max_clock_diff,
                         'pairing_note':'Source metadata groups algorithms into one RGB session; matching row counts are not an independent frame-correspondence proof',
                         'source_session_start_timezone_unspecified':rec['session_start'],
                         'derived_phase_interval_seconds':[lo,hi],'longest_author_zero_RR_interval_seconds':bounds,
                         'phase_matches_longest_zero_RR_bounds':bool(np.allclose(bounds,[lo,hi],rtol=0,atol=1e-8)),
                         'zero_RR_first_last_sample_times':first_last_zero,
                         'phase_bounds_match_zero_first_last_samples':bool(np.allclose(first_last_zero,[lo,hi],rtol=0,atol=1e-8)),
                         'phase_endpoint_note':'Compare source stop to last zero-RR timestamp separately from half-open sample support; preserve original source bounds',
                         'phase_is_not_manual_clinical_event':True,'verified_cross_device_alignment':False,
                         'native_record_count':1,'camera_algorithm_variants_are_not_extra_records':True})
    report={'status':'COMPLETE_ALL24_PARTIAL_NATIVE_AUDIT' if args.all else 'COMPLETE_FIXED3_PARTIAL_NATIVE_AUDIT',
            'source_sessions':24,'source_participants':12,'audited_sessions':len(sessions),
            'audited_distinct_participants':len({x['participant_id'] for x in sessions}),
            'files':file_audits,'sessions':sessions,'same_numeric_file_pairs':[
                [a['filename'],b['filename']] for i,a in enumerate(file_audits) for b in file_audits[i+1:]
                if a['whole_source_numeric_sha256']==b['whole_source_numeric_sha256']],
            'same_raw_signal_value_pairs':[
                [a['filename'],b['filename'],signal] for i,a in enumerate(file_audits) for b in file_audits[i+1:]
                for signal,h in a['signal_value_hashes'].items() if b['signal_value_hashes'].get(signal)==h],
            'source_raw_videos_not_available':True,'four_target_channels_complete':False,
            'manual_sleep_respiratory_events':False,'full_training_dedup_completed':False,
            'clinical_supervised_windows':None,'strict_training_nights_added':0,
            'existing_1475_repairs':0,'new_TimeBase_evaluations':0}
    dump(OUT/('AGH_full_native_audit.json' if args.all else 'AGH_pilot_native_audit.json'),report)
    print(json.dumps({'status':report['status'],'files':len(file_audits),'sessions':len(sessions),
                      'distinct_participants':report['audited_distinct_participants'],
                      'phase_first_last_sample_matches':[x['phase_bounds_match_zero_first_last_samples'] for x in sessions],
                      'max_camera_elapsed_difference':max(x.get('max_elapsed_vs_unix_increment_difference_seconds',0) for x in file_audits)}),flush=True)


if __name__=='__main__':main()

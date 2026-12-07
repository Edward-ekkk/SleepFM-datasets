"""Check complete multiplexed waveforms against independent expanded WFDB decoding."""
import collections,hashlib,json,sys
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from drivedb_native_reader import read_drivedb_native


def main():
    sys.path.insert(0,str(REPO/'private_cache/reader_dependencies'))
    import wfdb
    out=REPO/'dataset/catalog/two_tier/round016';m=json.loads((out/'DRIVEDB_download_manifest.json').read_text('utf8'))
    records=[];hashes=collections.defaultdict(list);channel_hashes=collections.defaultdict(list)
    for name in m['selected']:
        stem=REPO/'private_cache/two_tier_round016/DRIVEDB'/name;r=read_drivedb_native(stem)
        ref=wfdb.rdrecord(str(stem),physical=False,smooth_frames=False)
        physical=wfdb.rdrecord(str(stem),physical=True,smooth_frames=False)
        channels=[];full=hashlib.sha256()
        for i,c in enumerate(r['signals']):
            a=c['digital'];v=c['values'];assert np.array_equal(a,ref.e_d_signal[i]);assert np.allclose(v,physical.e_p_signal[i],atol=1e-10,equal_nan=True)
            full.update(a.astype('<i2').tobytes());f=np.isfinite(v)
            boundaries=np.r_[0,np.flatnonzero(a[1:]!=a[:-1])+1,len(a)]
            run=int(np.argmax(np.diff(boundaries)));start=int(boundaries[run]);stop=int(boundaries[run+1])
            span=(stop-start-1)/c['sampling_hz']
            key=(c['name'].lower(),c['sampling_hz'],c['gain'],c['baseline'],hashlib.sha256(a.astype('<i2').tobytes()).hexdigest())
            channel_hashes[key].append(name)
            channels.append({'name':c['name'],'samples':len(a),'sampling_hz':c['sampling_hz'],
                 'samples_per_frame':c['samples_per_frame'],'explicit_unit':c['explicit_unit'],
                 'gain':c['gain'],'finite_fraction':float(f.mean()),'min':float(v[f].min()) if f.any() else None,
                 'max':float(v[f].max()) if f.any() else None,'longest_identical_value_span_seconds':span,
                 'longest_identical_run_start_seconds':start/c['sampling_hz'],
                 'longest_identical_run_stop_exclusive_seconds':stop/c['sampling_hz'],
                 'longest_identical_run_digital_value':int(a[start]),
                 'missing_sentinel_samples':int(np.sum(a==-32768)),'digital_min_rail_samples':int(np.sum(a==-32767)),
                 'digital_max_rail_samples':int(np.sum(a==32767)),'checksum_pass':c['checksum_pass'],
                 'digital_sha256':hashlib.sha256(a.astype('<i2').tobytes()).hexdigest()})
        h=full.hexdigest();hashes[h].append(name)
        records.append({'record':name,'experiment':'drive17' if name.startswith('drive17') else name,
                        'duration_seconds':r['duration_seconds'],'frame_hz':r['frame_hz'],'channels':channels,
                        'independent_WFDB_all_digital_samples_equal':True,'independent_WFDB_physical_allclose':True,
                        'independent_WFDB_version':wfdb.__version__,'full_digital_sha256':h,
                        'clinical_event_supervision_windows':0,'person_identity_established':False})
        print(name,round(r['duration_seconds'],3),'seconds',[(c['name'],c['sampling_hz'],c['missing_sentinel_samples']) for c in channels],flush=True)
    existing=collections.defaultdict(set)
    for p in (REPO/'dataset/partially_compatible').glob('*/PAYLOADS.json'):
        if p.parent.name=='DRIVEDB':continue
        for f in json.loads(p.read_text('utf8')).get('files',[]):
            if f.get('sha256'):existing[f['sha256']].add(p.parent.name)
    matches=[]
    for f in m['files']:
        if f['filename'].endswith('.dat') and f['sha256'] in existing:matches.append({'filename':f['filename'],'sources':sorted(existing[f['sha256']])})
    # Different channel sets can conceal duplicate waveform views from whole-file hashes.
    overlap=[]
    for i,left in enumerate(records):
        ld={c['name'].lower():c for c in left['channels']}
        for right in records[i+1:]:
            rd={c['name'].lower():c for c in right['channels']};shared=sorted(set(ld)&set(rd))
            equal=[n for n in shared if all(ld[n][k]==rd[n][k] for k in ['sampling_hz','gain','digital_sha256'])]
            if 'ecg' in equal and 'resp' in equal:
                overlap.append({'records':[left['record'],right['record']],'exact_matching_channels':equal,
                                'all_shared_channels_equal':equal==shared,'duration_seconds':left['duration_seconds'],
                                'do_not_count_as_independent_records':True})
    mapping={r['record']:r['experiment'] for r in records}
    for group in overlap:
        for n in group['records']:mapping[n]=group['records'][0]
    report={'status':'NATIVE_DRIVING_RECORDINGS_VERIFIED_PARTIAL_ONLY','records':records,
            'original_record_segments_acquired':len(records),'represented_experiments':len(set(r['experiment'] for r in records)),
            'independent_people_count':None,'complete_numeric_duplicate_groups':[v for v in hashes.values() if len(v)>1],
            'same_named_channel_exact_duplicate_groups':[{'channel':k[0],'records':v} for k,v in channel_hashes.items() if len(v)>1],
            'cross_view_record_overlap_groups':overlap,'conservative_record_group_mapping':mapping,
            'conservative_groups_after_split_and_cross_view_merging':len(set(mapping.values())),
            'existing_public_manifest_exact_waveform_file_matches':matches,'full_training_dedup_completed':False,
            'clinical_sleep_labels_present':False,'new_strict_training_nights':0,'new_TimeBase_evaluations':0,
            'quality_flags_do_not_establish_hardware_cause_or_apnea':True}
    dump(out/'DRIVEDB_native_audit.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='records'}))


if __name__=='__main__':main()

"""Audit paired processed device files, preserving sample times and missing values."""
import collections,hashlib,json,os,zipfile
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from sonata_native_reader import read_sonata_csv


def main():
    out=REPO/'dataset/catalog/two_tier/round010';manifest=json.loads((out/'SONATA_download_manifest.json').read_text('utf8'));assert manifest['status']=='SELECTED_COMPLETE_MEMBERS_VERIFIED_METADATA_STABLE' and not manifest['errors']
    base=REPO/'dataset/partially_compatible/DC-6de02f22ce1c';records=[];groups=collections.defaultdict(list);pairs=collections.defaultdict(list);files=[]
    for f in manifest['files']:
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];rel=f['member'].removeprefix('SONATA/');dest=(base/'data'/rel).resolve();dest.relative_to(base.resolve());dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():os.link(p,dest)
        assert sha(dest)==f['sha256'];files.append({**f,'path':dest.relative_to(REPO).as_posix(),'source_url':manifest['source_url'],'storage':'git_lfs','local_body_verified':True})
        if p.suffix=='.xlsx':
            with zipfile.ZipFile(p) as z:assert z.testzip() is None
            continue
        r=read_sonata_csv(p);t=r['published_time_seconds'];v=r['published_values'];dt=np.diff(t);parts=rel.split('/');key='/'.join(parts[:2]);h=hashlib.sha256(np.c_[t,v].astype('<f8').tobytes()).hexdigest();groups[h].append(rel)
        report={'member':f['member'],'source_person_id':parts[0],'song':parts[1],'device':parts[2],'signal_file':parts[3],'rows':len(v),'time_range_seconds':[float(t[0]),float(t[-1])],'nonincreasing_time_steps':int(np.sum(dt<=0)),'finite_time_fraction':float(np.isfinite(t).mean()),'finite_value_fraction':float(np.isfinite(v).mean()),'published_step_median_seconds':float(np.median(dt)),'max_time_step_seconds':float(dt.max()),'steps_over_0p003_seconds':int(np.sum(dt>0.003)),'hardware_sampling_hz':r['hardware_sampling_hz'],'published_resampled_hz':500,'whole_time_value_sha256':h,'apnea_supervision_windows':0}
        records.append(report);pairs[key].append((rel,t))
    align=[]
    for key,views in pairs.items():
        reference=next(t for name,t in views if '/RESP_' in name)
        align.append({'source_person_song':key,'modalities':len(views),'all_published_time_arrays_equal_to_RESP':all(np.array_equal(t,reference) for name,t in views),'original_cross_device_clock_drift_verified':False,'source_resampled_alignment_not_hardware_sync_proof':True})
    dump(out/'SONATA_native_audit.json',{'status':'ALL_SELECTED_PAIRED_CSV_AUDITED_PARTIAL_PROCESSED_ONLY','records':records,'paired_time_checks':align,'participant_song_exports':len(pairs),'actual_raw_hardware_recordings_added':0,'same_person_song_modalities_not_independent':True,'exact_full_time_value_duplicate_groups':[v for v in groups.values() if len(v)>1],'demographics_workbook_crc_only':True,'author_artifact_removed_PPG_not_real_fault_ground_truth':True,'full_archive_md5_verified':False,'complete_selected_member_CRC_verified':True,'before_after_publisher_metadata_stable':True,'full_training_dedup_completed':False,'new_strict_training_nights':0})
    dump(base/'PAYLOADS.json',{'source':'DC-6de02f22ce1c','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),'processed_exports_not_native_hardware':True,'publication_status':'PENDING_LFS_PUSH_AND_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    for f in files:
        if '/RESP_' in f['path']:
            r=read_sonata_csv(REPO/f['path']);assert r['hardware_sampling_hz']==250 and r['published_resampled_hz']==500 and r['clinical_apnea_events'] is None
    dump(out/'SONATA_reader_checks.json',{'status':'PASS','paired_exports_readable':True,'hardware_rate_not_confused_with_500hz_export':True,'no_fabricated_event_or_fault_labels':True})
    print(json.dumps({'csv':len(records),'paired_exports':len(pairs),'alignment':align,'finite_failures':[r['member'] for r in records if r['finite_value_fraction']<1],'gapped_time_files':[r['member'] for r in records if r['steps_over_0p003_seconds']]}))


if __name__=='__main__':main()

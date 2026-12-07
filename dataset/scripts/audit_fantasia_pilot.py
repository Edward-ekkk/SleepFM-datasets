"""Cross-check packed decoding with independent WFDB reads and preserve beat annotations."""
import collections,hashlib,json,os,sys
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from fantasia_native_reader import read_fantasia_native


def main():
    sys.path.insert(0,str(REPO/'private_cache/reader_dependencies'))
    import wfdb
    out=REPO/'dataset/catalog/two_tier/round011';root=REPO/'private_cache/two_tier_round011/FANTASIA';base=REPO/'dataset/partially_compatible/github_1358907762';manifest=json.loads((out/'FANTASIA_download_manifest.json').read_text('utf8'));assert len(manifest['files'])==9 and not manifest['errors'];ids=json.loads((out/'FANTASIA_pilot_selection.json').read_text('utf8'))['selected'];records=[];groups=collections.defaultdict(list)
    for rid in ids:
        r=read_fantasia_native(root/rid);a=r['digital'];v=r['signals'];errors=[]
        for start in [0,len(a)//2,len(a)-256]:
            other=wfdb.rdrecord(str(root/rid),sampfrom=start,sampto=start+256,physical=False);assert np.array_equal(other.d_signal,a[start:start+256])
            physical=wfdb.rdrecord(str(root/rid),sampfrom=start,sampto=start+256,physical=True).p_signal;assert np.allclose(physical,v[start:start+256],equal_nan=True,atol=1e-10);errors.append(float(np.nanmax(np.abs(physical-v[start:start+256]))))
        beats=wfdb.rdann(str(root/rid),'ecg');h=hashlib.sha256(a.astype('<i2').tobytes()).hexdigest();groups[h].append(rid)
        records.append({'record_id':rid,'age_group':'young' if rid[2]=='y' else 'older','signal_names':r['signal_names'],'samples':len(a),'sampling_hz':r['sampling_hz'],'duration_seconds':r['record_duration_seconds'],'wfdb_format':r['wfdb_format'],'channel_checks':r['channel_checks'],'independent_WFDB_version':wfdb.__version__,'independent_decoding_first_middle_last_equal':True,'physical_probe_max_error':max(errors),'finite_fraction_by_channel':{name:float(np.isfinite(v[:,i]).mean()) for i,name in enumerate(r['signal_names'])},'heartbeat_annotation_count':len(beats.sample),'heartbeat_symbols':dict(collections.Counter(beats.symbol)),'heartbeat_out_of_range':int(np.sum((beats.sample<0)|(beats.sample>=len(a)))),'heartbeat_nonincreasing_steps':int(np.sum(np.diff(beats.sample)<=0)),'full_digital_signal_sha256':h,'heartbeat_labels_are_not_respiratory_events':True,'units_not_explicit_in_header':True,'raw_sensor_subtype_not_certified':True,'apnea_supervision_windows':0})
    files=[]
    for f in manifest['files']:
        p=root/f['filename'];target=base/'data'/f['filename'];target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():os.link(p,target)
        assert sha(target)==f['sha256'];files.append({**f,'path':target.relative_to(REPO).as_posix(),'source_url':f['url'],'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':'github:1358907762','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),'publication_status':'PENDING_LFS_PUSH_AND_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    report={'status':'THREE_NATIVE_RESTING_RECORDS_VERIFIED_PARTIAL_ONLY','records':records,'numeric_complete_record_duplicate_groups':[v for v in groups.values() if len(v)>1],'source_total_records':40,'actually_acquired_records':3,'legacy_subset_and_github_mirror_not_new_cohorts':True,'full_training_dedup_completed':False,'new_strict_training_nights':0,'model_inference_performed':False};dump(out/'FANTASIA_native_audit.json',report)
    print(json.dumps({'status':report['status'],'records':[(r['record_id'],r['wfdb_format'],r['duration_seconds'],r['heartbeat_out_of_range']) for r in records],'duplicate_groups':report['numeric_complete_record_duplicate_groups']}))


if __name__=='__main__':main()

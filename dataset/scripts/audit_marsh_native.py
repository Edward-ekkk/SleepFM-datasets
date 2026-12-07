"""Verify every released MARSH waveform and preserve inconsistent original markers."""
import collections,hashlib,json,os
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from marsh_native_reader import read_marsh_native


def main():
    out=REPO/'dataset/catalog/two_tier/round009';root=REPO/'private_cache/two_tier_round009/MARSH/extracted/MARSH';base=REPO/'dataset/partially_compatible/DC-f010c851ca7e';ids=sorted(p.name for p in root.iterdir() if p.is_dir());assert len(ids)==29
    records=[];groups=collections.defaultdict(list);whole=collections.defaultdict(list);files=[]
    source=json.loads((out/'MARSH_download_manifest.json').read_text('utf8'))['files'][0]
    for rid in ids:
        r=read_marsh_native(root,rid);signals={};annotations={};combined=hashlib.sha256()
        for name,a in r['signals'].items():
            b=a.astype('<f8').tobytes();h=hashlib.sha256(b).hexdigest();combined.update(name.encode()+str(len(a)).encode()+bytes.fromhex(h));rate=r['paper_reported_sampling_hz'][name]
            signals[name]={'samples':len(a),'finite_fraction':float(np.isfinite(a).mean()),'dtype':str(a.dtype),'minimum':float(a.min()),'maximum':float(a.max()),'consecutive_equal_steps':int(np.sum(np.diff(a)==0)),'full_array_sha256':h,'paper_rate_hz':rate,'nominal_duration_seconds_if_paper_rate':len(a)/rate if rate else None,'no_timestamp_vector':True}
        for name,a in r['source_peak_positions'].items():
            channel=name.removesuffix('_annot');n=len(r['signals'][channel]);d=np.diff(a.astype(float))
            annotations[name]={'count':len(a),'minimum':float(a.min()),'maximum':float(a.max()),'finite_fraction':float(np.isfinite(a).mean()),'noninteger_values':int(np.sum(a!=np.round(a))),'nonincreasing_steps':int(np.sum(d<=0)),'duplicate_values':len(a)-len(np.unique(a)),'outside_same_channel_zero_based_hypothesis':int(np.sum((a<0)|(a>=n))),'outside_same_channel_one_based_hypothesis':int(np.sum((a<1)|(a>n))),'clock_conversion_performed':False}
        groups[combined.hexdigest()].append(rid)
        records.append({'record_id':rid,'signals':signals,'annotations':annotations,'nasal_to_ip_length_ratio':len(r['signals']['NASAL'])/len(r['signals']['IP']),'nasal_marker_max_over_ip_sample_count':float(r['source_peak_positions']['NASAL_annot'].max())/len(r['signals']['IP']),'marker_units_not_inferred_from_length_ratio':True,'four_signal_hash':combined.hexdigest(),'model_quartet_present':False,'apnea_supervision_windows':0})
    for p in sorted(root.rglob('*')):
        if not p.is_file():continue
        rel=p.relative_to(root);target=(base/'data'/rel).resolve();target.relative_to(base.resolve());target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():os.link(p,target)
        h=sha(p);assert sha(target)==h;whole[h].append(rel.as_posix())
        files.append({'path':target.relative_to(REPO).as_posix(),'bytes':p.stat().st_size,'sha256':h,'archive_member':'MARSH/'+rel.as_posix(),'source_url':source['url'],'storage':'git_lfs','local_body_verified':True})
    assert len(files)==233
    dump(base/'PAYLOADS.json',{'source':'DC-f010c851ca7e','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),'archive_md5_verified':True,'archive_sha256':source['sha256'],'publication_status':'PENDING_LFS_PUSH_AND_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    report={'status':'ALL_29_RAW_RECORDS_AUDITED_PARTIAL_ONLY','records':records,'numeric_four_signal_duplicate_groups':[v for v in groups.values() if len(v)>1],'whole_member_duplicate_groups':[v for v in whole.values() if len(v)>1],'source_record_count':29,'raw_files_and_sidecars':233,'signals_available':['ECG','IP','NASAL_THERMISTOR','PPG'],'required_model_quartet_available':False,'annotations_are_peak_markers_not_sleep_apnea':True,'all_marker_time_conversions_held':True,'new_strict_training_nights':0,'full_training_dedup_completed':False}
    dump(out/'MARSH_native_audit.json',report)
    # Check the published folder path and preservation of two observed abnormalities.
    a=read_marsh_native(base/'data','0005');b=read_marsh_native(base/'data','1707')
    assert a['source_peak_positions']['ECG_annot'].max()>len(a['signals']['ECG'])
    assert np.any(np.diff(a['source_peak_positions']['IP_annot'])<=0)
    assert b['annotation_time_seconds'] is None and b['apnea_event_truth'] is None
    dump(out/'MARSH_reader_checks.json',{'status':'PASS','published_directory_readable':True,'out_of_bounds_ECG_markers_preserved':True,'nonincreasing_IP_markers_preserved':True,'no_implicit_marker_sort_clip_or_clock_conversion':True})
    print(json.dumps({'records':len(records),'files':len(files),'ECG_outside_records':[r['record_id'] for r in records if r['annotations']['ECG_annot']['outside_same_channel_one_based_hypothesis']],'nonincreasing_annotations':[(r['record_id'],k) for r in records for k,v in r['annotations'].items() if v['nonincreasing_steps']],'raw_duplicate_groups':report['numeric_four_signal_duplicate_groups']}))


if __name__=='__main__':main()

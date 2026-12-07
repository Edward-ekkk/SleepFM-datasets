"""Verify all deposited human excerpts without counting the animal example as adult PSG."""
import collections,hashlib,json,os,re,zipfile
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from rsa_toolbox_native_reader import read_rsa_toolbox


def main():
    out=REPO/'dataset/catalog/two_tier/round010';root=REPO/'private_cache/two_tier_round010/RSA_TOOLBOX';base=REPO/'dataset/partially_compatible/DC-f6e10cc88fb3';records=[];groups=collections.defaultdict(list)
    for species in ['human','rat']:
        p=root/(species+'.zip')
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            names=sorted(n for n in z.namelist() if n.endswith('.txt'))
            assert len(names)==(15 if species=='human' else 1)
            for name in names:
                rid=name.split('/')[-1].removesuffix('.txt');r=read_rsa_toolbox(p,rid,species);a=np.c_[r['ECG'],r['RESP']];h=hashlib.sha256(a.astype('<f8').tobytes()).hexdigest();groups[h].append(species+'/'+rid)
                records.append({'species':species,'record_id':rid,'member':name,'member_crc32':z.getinfo(name).CRC,'member_crc_verified':True,'member_sha256':hashlib.sha256(z.read(name)).hexdigest(),'samples':len(a),'published_sampling_hz':r['published_sampling_hz'],'nominal_duration_seconds':len(a)/r['published_sampling_hz'],'actual_timestamps_present':False,'finite_fraction':{k:float(np.isfinite(r[k]).mean()) for k in ['ECG','RESP']},'signal_ranges':{k:[float(r[k].min()),float(r[k].max())] for k in ['ECG','RESP']},'source_respiration_resampled':r['respiration_is_resampled_by_author'],'source_respiration_hardware_hz':r['respiration_hardware_rate_hz'],'whole_numeric_pair_sha256':h,'apnea_windows':0})
    manifests=json.loads((out/'RSA_TOOLBOX_download_manifest.json').read_text('utf8'))['files'];files=[]
    for f in manifests:
        p=root/f['filename'];target=base/'data'/f['filename'];target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():os.link(p,target)
        assert sha(target)==f['sha256'];files.append({**f,'path':target.relative_to(REPO).as_posix(),'source_url':f['url'],'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':'DC-f6e10cc88fb3','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),'publication_status':'PENDING_LFS_PUSH_AND_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    report={'status':'ALL_15_HUMAN_AND_ONE_SEPARATE_ANIMAL_EXAMPLE_AUDITED','records':records,'human_original_excerpts':15,'rat_example_excerpts':1,'human_and_rat_not_pooled':True,'numeric_pair_duplicate_groups':[v for v in groups.values() if len(v)>1],'new_sleep_records':0,'new_strict_training_nights':0,'full_training_dedup_completed':False,'no_synthetic_clinical_labels':True};dump(out/'RSA_TOOLBOX_native_audit.json',report)
    r=read_rsa_toolbox(base/'data/rat.zip','R00','rat');assert r['respiration_hardware_rate_hz']==200 and r['published_sampling_hz']==500 and r['respiration_is_resampled_by_author']
    r=read_rsa_toolbox(base/'data/human.zip','S00');assert r['apnea_event_truth'] is None and r['actual_acquisition_timestamps'] is None
    dump(out/'RSA_TOOLBOX_reader_checks.json',{'status':'PASS','public_folder_archives_readable':True,'rat_resampled_sensor_not_misreported_native_500hz':True,'nominal_clock_distinguished_from_original_timestamps':True})
    print(json.dumps({'records':[(r['species'],r['record_id'],r['samples'],r['nominal_duration_seconds']) for r in records],'duplicate_groups':report['numeric_pair_duplicate_groups']}))


if __name__=='__main__':main()

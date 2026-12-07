"""Publish canonical CC0 sensor/label files only; do not mirror bundled application assets."""
import hashlib,json,zipfile
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from gdansk_rhythm_native_reader import read_gdansk_pair


def main():
    out=REPO/'dataset/catalog/two_tier/round008'
    archive=REPO/'private_cache/two_tier_round008/GDANSK/Breath_dataset_and_apps.zip'
    base=REPO/'dataset/partially_compatible/DC-6058989292ce';files=[];evidence=[]
    acquisition=json.loads((out/'GDANSK_download_manifest.json').read_text('utf8'))['files'][0]
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for info in z.infolist():
            name=info.filename
            if info.is_dir() or not name.startswith('data/'):continue
            assert name.endswith(('.csv','.txt')) and '..' not in name.split('/')
            p=(base/name).resolve();p.relative_to(base.resolve());b=z.read(info)
            p.parent.mkdir(parents=True,exist_ok=True)
            if not p.exists():p.write_bytes(b)
            h=hashlib.sha256(b).hexdigest();assert sha(p)==h
            files.append({'path':p.relative_to(REPO).as_posix(),'bytes':len(b),'sha256':h,'archive_member':name,'source_url':acquisition['url'],'storage':'git_lfs','local_body_verified':True,'archive_crc_verified':True})
        for name,lines,finding in [
            ('scripts/normalization.py',[15,30],'Valid moving average shortens data. Rolling normalization outputs the last sample of the preceding window; its time support differs from raw row i.'),
            ('scripts/categorise_automatically.py',[74,110],'Writer pairs transformed values with the original times prefix; no smoothing time-centre correction is shown.'),
            ('scripts/categorise_by_model.py',[20,69],'Model-based label path also shortens data, with no explicit provenance selecting this route per file.'),
            ('scripts/load_data.py',[7,16],'Author loader always skips the first CSV line; our reader preserves the real first row of the two headerless files.'),
            ('scripts/transfer_labels.py',[47,64],'Transfer uses nearest timestamps within 0.1 seconds; this is not independent sensor clock synchronization evidence.'),
            ('scripts/labelling.py',[19,88],'Manual editor accepts labels -1,0,1,2,999; source labels are not clinical sleep-apnea annotations.')]:
            member='code/brp-ml-model-main/'+name
            evidence.append({'archive_member':member,'sha256':hashlib.sha256(z.read(member)).hexdigest(),'line_range':lines,'review_finding':finding,'author_code_executed':False})
    assert len(files)==92
    dump(base/'PAYLOADS.json',{'source':'DC-6058989292ce','files':files,'files_count':len(files),'bytes':sum(x['bytes'] for x in files),'original_archive_sha256':acquisition['sha256'],'excluded_code_data_copies':92,'publication_status':'PENDING_LFS_PUSH_AND_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    dump(out/'GDANSK_label_semantics_evidence.json',{'status':'SOURCE_PROVENANCE_REVIEWED_RAW_LABEL_ALIGNMENT_HOLD','sources':evidence,'automatic_label_transfer_to_raw':False,'physical_sensor_delay_corrected':False,'new_clinical_apnea_windows':0})
    checks=[]
    for name in ['data/inode_acc/raw/acc_normal.csv','data/tens/synchronous_with_inode_acc/raw/tens_normal.csv','data/wit_motion_acc/raw/acc_cough.csv']:
        a=read_gdansk_pair(archive,name);b=read_gdansk_pair(base,name)
        for key in ['raw_values','source_raw_time_seconds','source_normalized_values','source_phase_labels','source_label_time_seconds']:assert np.array_equal(a[key],b[key])
        assert b['label_assignment_to_raw_status'].startswith('HOLD') and b['apnea_event_truth'] is None
        if 'normal.csv' in name:assert b['raw_headerless_first_sample_preserved'] and b['source_raw_time_seconds'][0]==0
        checks.append({'member':name,'archive_and_published_folder_equal':True,'raw_first_row_preserved':True,'no_unverified_raw_label_assignment':True})
    dump(out/'READER_VERIFICATION.json',{'status':'PASS','checks':checks})
    print(json.dumps({'files':len(files),'bytes':sum(x['bytes'] for x in files),'checks':'PASS'}))


if __name__=='__main__':main()

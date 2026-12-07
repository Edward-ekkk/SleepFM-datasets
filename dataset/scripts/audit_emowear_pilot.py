"""Audit native paired waveforms and distinguish device log events from apnea truth."""
import csv,hashlib,io,json,zipfile
import numpy as np
from stage_two_tier_payloads import REPO,dump
from emowear_native_reader import read_bh3_waveform,read_e4_bvp


def main():
    out=REPO/'dataset/catalog/two_tier/round012';root=REPO/'private_cache/two_tier_round012/EMOWEAR/raw'
    reports=[];hashes={}
    for folder in sorted(root.iterdir()):
        if not folder.is_dir():continue
        row={'participant':folder.name,'archives':[],'waveforms':{}}
        for p in [folder/'bh3.zip',folder/'e4.zip']:
            with zipfile.ZipFile(p) as z:
                assert z.testzip() is None
                row['archives'].append({'filename':p.name,'members':len(z.infolist()),'all_member_crc_pass':True})
                if p.name=='bh3.zip':
                    event=next(n for n in z.namelist() if n.endswith('_Event_Data.csv'))
                    er=list(csv.DictReader(io.StringIO(z.read(event).decode('utf8')),skipinitialspace=True))
                    row['device_log_events']={'count':len(er),'types':sorted(set(r['Type'] for r in er)),'sources':sorted(set(r['Source'] for r in er)),'clinical_annotations':False}
                    bb=next(n for n in z.namelist() if n.endswith('_BB.csv'))
                    br=list(csv.DictReader(io.StringIO(z.read(bb).decode('utf8'))))
                    row['device_breath_intervals']={'count':len(br),'rows_with_blank_time':sum(not r['Time'] for r in br),'manual_breath_marks':False,'event_times_not_constructed':True}
                else:row['e4_tags_count']=len(z.read('tags.csv').splitlines())
        h=hashlib.sha256()
        for name in ['RESP','ECG']:
            r=read_bh3_waveform(folder/'bh3.zip',name);t=r['source_clock_without_timezone'];x=r['source_values'];steps=np.diff(t).astype('timedelta64[ms]').astype(np.int64);expected=int(1000/r['nominal_sampling_hz'])
            h.update(name.encode());h.update(x.astype('<f8').tobytes())
            row['waveforms'][name]={'samples':len(x),'first_source_clock':str(t[0]),'last_source_clock':str(t[-1]),'span_seconds':float(r['relative_seconds'][-1]),'nominal_hz':r['nominal_sampling_hz'],
                'median_step_ms':float(np.median(steps)),'max_step_ms':int(steps.max()),'nonincreasing_steps':int((steps<=0).sum()),'steps_different_from_nominal':int((steps!=expected).sum()),
                'invalid_source_sentinel_samples':int(r['source_declared_invalid_mask'].sum()),'finite_fraction_before_mask':float(np.isfinite(x).mean()),'declared_invalid_fraction':float(r['source_declared_invalid_mask'].mean()),'raw_min':float(x.min()),'raw_max':float(x.max())}
        r=read_e4_bvp(folder/'e4.zip');x=r['values'];h.update(b'BVP');h.update(x.astype('<f8').tobytes())
        row['waveforms']['BVP']={'samples':len(x),'sampling_hz':r['sampling_hz'],'source_utc_start_seconds':r['source_utc_start_seconds'],'nominal_span_seconds':float(r['relative_nominal_seconds'][-1]),'finite_fraction':float(np.isfinite(x).mean()),'not_SpO2':True,'per_sample_clock_not_available':True}
        row['cross_device_alignment']='HOLD: BH3 local device time has no timezone; E4 UTC start plus nominal samples; no synchronization parameters or clock shift applied.'
        row['whole_native_three_waveform_sha256']=h.hexdigest();hashes.setdefault(h.hexdigest(),[]).append(folder.name);reports.append(row)
    dump(out/'EMOWEAR_native_audit.json',{'status':'THREE_NATIVE_PAIRED_DEVICE_PILOTS_AUDITED_PARTIAL_ONLY','participants':len(reports),'records':reports,
        'exact_complete_waveform_duplicates':[v for v in hashes.values() if len(v)>1],
        'original_archive_files_acquired':6,'full_parent_archive_md5_verified':False,'clinical_event_windows':0,'strict_training_nights':0,'full_training_dedup_completed':False,
        'missing_model_channels':['native airflow','SpO2','independent abdominal effort'],
        'scope':'All inner ZIP CRCs; main RESP/ECG/BVP numerical streams; source log and breath-interval semantics. Other included modalities retained, not claimed individually calibrated.'})
    print(json.dumps({'participants':len(reports),'respiration':[{k:v for k,v in r['waveforms']['RESP'].items()} for r in reports],'device_event_counts':[r['device_log_events'] for r in reports]},ensure_ascii=False))


if __name__=='__main__':main()

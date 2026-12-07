"""Audit all raw/label members and expose embedded duplicates instead of counting fixtures."""
import collections,hashlib,json,zipfile
from pathlib import Path
import numpy as np
from gdansk_rhythm_native_reader import read_gdansk_pair
from stage_two_tier_payloads import REPO,dump


def main():
    out=REPO/'dataset/catalog/two_tier/round008';p=REPO/'private_cache/two_tier_round008/GDANSK/Breath_dataset_and_apps.zip';records=[];errors=[];numeric=collections.defaultdict(list);whole=collections.defaultdict(list)
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        members=[i.filename for i in z.infolist() if not i.is_dir()]
        for name in members:
            if name.startswith('data/') or name.startswith('code/brp-ml-model-main/data/'):
                whole[hashlib.sha256(z.read(name)).hexdigest()].append(name)
        raw=sorted(n for n in members if n.startswith('data/') and '/raw/' in n and n.endswith('.csv'))
        for name in raw:
            try:
                r=read_gdansk_pair(p,name);t=r['source_raw_time_seconds'];v=r['raw_values'];labels=r['source_phase_labels'];dt=np.diff(t);pos=dt[dt>0];med=float(np.median(pos)) if len(pos) else None;nt=r['source_label_time_seconds'];h=hashlib.sha256(np.c_[t,v].astype('<f8').tobytes()).hexdigest();numeric[h].append(name)
                record={'raw_member':name,'label_member':name.replace('/raw/','/labelled/').removesuffix('.csv')+'.txt','raw_rows':len(v),'label_rows':len(labels),'raw_time_range_seconds':[float(t.min()),float(t.max())],'raw_time_span_seconds':float(t[-1]-t[0]),'raw_nonincreasing_timestamp_steps':int(np.sum(dt<=0)),'label_nonincreasing_timestamp_steps':int(np.sum(np.diff(nt)<=0)),'nominal_sampling_hz':r['nominal_sampling_hz'],'median_positive_dt_seconds':med,'min_positive_dt_seconds':float(pos.min()) if len(pos) else None,'max_dt_seconds':float(dt.max()),'steps_gt_1p5_median':int(np.sum(dt>1.5*med)) if med else None,'raw_finite_fraction':float(np.isfinite(v).mean()),'normalized_finite_fraction':float(np.isfinite(r['source_normalized_values']).mean()),'normalized_range':[float(r['source_normalized_values'].min()),float(r['source_normalized_values'].max())],'source_phase_label_counts':{str(k):int(c) for k,c in zip(*np.unique(labels,return_counts=True))},'raw_label_row_clock_matches':r['raw_label_row_clock_matches'],'label_assignment_to_raw_status':r['label_assignment_to_raw_status'],'numeric_raw_time_value_sha256':h,'apnea_event_windows':0,'timebase_training_ready':False}
                record.update({k:r[k] for k in ['raw_headerless_first_sample_preserved','label_clock_raw_prefix_offsets']})
                record['nominal_sampling_hz']=r['nominal_sampling_hz']
                records.append(record)
            except Exception as e:errors.append({'member':name,'error':str(e)})
    report={'status':'ALL_DATA_RAW_LABEL_PAIRS_AUDITED_PARTIAL_ONLY' if not errors else 'PARTIAL_PARSE_HOLD','archive_total_files':len(members),'canonical_data_members':sum(n.startswith('data/') for n in members),'canonical_raw_members':len(raw),'records':records,'errors':errors,'duplicate_raw_time_value_groups':[v for v in numeric.values() if len(v)>1],'duplicate_complete_member_groups_including_code_copies':[v for v in whole.values() if len(v)>1],'publisher_participants':3,'independent_session_count_not_certified':True,'sensor_pairs_and_label_versions_not_independent_records':True,'label_999_is_noise_not_clinical_apnea':True,'full_training_dedup_completed':False,'new_strict_training_nights':0}
    dump(out/'GDANSK_native_audit.json',report);print(json.dumps({'pairs':len(records),'errors':errors,'clock_assignment_hold_count':sum(r['label_assignment_to_raw_status'].startswith('HOLD') for r in records),'raw_duplicate_groups':report['duplicate_raw_time_value_groups'],'copy_duplicate_groups':len(report['duplicate_complete_member_groups_including_code_copies'])}),flush=True)


if __name__=='__main__':main()

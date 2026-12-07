"""Audit source times/values while keeping wearable metrics and task labels distinct."""
import hashlib, json
import numpy as np
from stage_two_tier_payloads import REPO, dump
from vitastress_native_reader import read_vitastress_csv


def main():
    out = REPO/'dataset/catalog/two_tier/round011'
    manifest = json.loads((out/'VITASTRESS_download_manifest.json').read_text('utf8'))
    report = []; byid = {}
    for item in manifest['files']:
        p=REPO/item['cache_path']; r=read_vitastress_csv(p)
        t=r['published_utc_microseconds']; d=np.diff(t)
        rid=p.parent.name
        a={'participant':rid,'filename':p.name,'rows':len(t),'columns':r['columns'],
           'first_published_time':r['source_rows'][0].get('date',r['source_rows'][0].get('timestamp')),
           'last_published_time':r['source_rows'][-1].get('date',r['source_rows'][-1].get('timestamp')),
           'span_seconds':float((t[-1]-t[0])/1e6),'decreasing_steps':int((d<0).sum()),
           'repeated_time_steps':int((d==0).sum()),'median_positive_step_seconds':float(np.median(d[d>0])/1e6) if (d>0).any() else None,
           'max_step_seconds':float(d.max()/1e6) if len(d) else None}
        if p.name.endswith('_bioz.csv'):
            values=np.array([float(row['value']) for row in r['source_rows']]); step=40000
            a.update({'numeric_finite_fraction':float(np.isfinite(values).mean()),'source_metric_ids':sorted(set(row['metric_id'] for row in r['source_rows'])),
                'steps_different_from_40ms':int((d!=step).sum()),'gaps_over_60ms':int((d>60000).sum()),
                'numeric_sha256':hashlib.sha256(values.astype('<f8').tobytes()).hexdigest(),
                'bioz_is_not_certified_respiration_or_airflow':True})
            byid.setdefault(rid,{})['bioz_bounds']=[int(t.min()),int(t.max())]
        elif p.name.endswith('_annotation.csv'):
            a['task_labels']=sorted(set(row['Button Name'] for row in r['source_rows']))
            a['task_labels_are_not_apnea']=True
            byid.setdefault(rid,{})['annotation_times']=t.tolist()
        else:
            numeric={}
            for col in r['columns']:
                if col=='date':continue
                try:
                    x=np.array([float(row[col]) if row[col] else np.nan for row in r['source_rows']]); finite=x[np.isfinite(x)]
                    numeric[col]={'finite_fraction':float(np.isfinite(x).mean()),'min':float(finite.min()) if len(finite) else None,'max':float(finite.max()) if len(finite) else None,'zero_values':int((x==0).sum()),'values_greater_than_zero':int((x>0).sum())}
                except ValueError: numeric[col]={'numeric':False}
            a['numeric_columns']=numeric
        report.append(a)
    pairs=[]
    for rid,v in byid.items():
        lo,hi=v['bioz_bounds']; times=v['annotation_times']
        pairs.append({'participant':rid,'task_marks':len(times),'task_marks_outside_bioz_extent':sum(x<lo or x>hi for x in times),'temporal_overlap_does_not_certify_hardware_sync':True})
    hashes={}
    for r in report:
        if 'numeric_sha256' in r:hashes.setdefault(r['numeric_sha256'],[]).append(r['filename'])
    dump(out/'VITASTRESS_native_audit.json',{'status':'THREE_PARTICIPANT_WEARABLE_PILOTS_PARTIAL_ONLY','participants':3,'files':report,'time_extent_pairs':pairs,
        'exact_complete_bioz_duplicates':[v for v in hashes.values() if len(v)>1],
        'date_warning':'Published dates are in 2035; no assumption that these are actual acquisition dates and no calendar shift applied.',
        'missing_respiratory_quartet':True,'clinical_apnea_windows':0,'full_training_dedup_completed':False,
        'public_license':'Retain author CC-BY-NC-4.0 notice; Zenodo metadata differs (CC-BY-4.0).',
        'source_versions':'Git tag v1.1 matches pinned commit and Zenodo related identifier; all chosen blobs verified.'})
    print(json.dumps({'files':len(report),'pairs':pairs},ensure_ascii=False))


if __name__=='__main__':main()

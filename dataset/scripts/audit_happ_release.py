"""Audit all acquired HAPP numeric records; no fabricated clocks or missingness masks."""
import collections,datetime,hashlib,json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from happ_release_reader import read_happ,NUMERIC

def main():
    out=REPO/'dataset/catalog/two_tier/round021';m=json.loads((out/'HAPP_download_manifest.json').read_text('utf8'))
    rows=[];groups=collections.defaultdict(list)
    for f in m['files']:
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];r=read_happ(p)
        ref=np.loadtxt(p,delimiter=',',skiprows=1,usecols=[0,2,3,4,5,6,7,8]);assert np.array_equal(ref,r['values'],equal_nan=True)
        refclock=[]
        for s in r['original_time_strings']:
            d=datetime.datetime.strptime(s,'%H:%M:%S').time();refclock.append(d.hour*3600+d.minute*60+d.second)
        t=r['time_of_day_seconds'];assert np.array_equal(t,refclock);dt=np.diff(t)
        full=hashlib.sha256(r['values'].astype('<f8').tobytes()).hexdigest();groups[full].append(p.stem)
        params=[]
        for name,v in r['parameters'].items():
            edges=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)];run=int(np.max(np.diff(edges)));finite=np.isfinite(v)
            params.append({'name':name,'finite_fraction':float(finite.mean()),'minimum':float(v[finite].min()) if finite.any() else None,
                'maximum':float(v[finite].max()) if finite.any() else None,'longest_constant_samples':run})
        rows.append({'record':p.stem,'samples':len(t),'first_time':r['original_time_strings'][0],'last_time':r['original_time_strings'][-1],
            'first_last_time_of_day_span_seconds':int(t[-1]-t[0]),'nonincreasing_steps':int(np.sum(dt<=0)),
            'positive_gaps_above1_second':int(np.sum(dt>1)),'min_step_seconds':int(dt.min()),'max_step_seconds':int(dt.max()),
            'sample_count_at_nominal1Hz_seconds':len(t),'altitudes':sorted(set(r['parameters']['Altitude'].tolist())),
            'SpO2_outside0to100_samples':int(np.sum((r['parameters']['SPO2']<0)|(r['parameters']['SPO2']>100))),
            'parameters':params,'full_numeric_values_sha256':full,'independent_full_numeric_and_clock_comparison':True})
    dump(out/'HAPP_native_audit.json',{'records_audited':len(rows),'records':rows,'exact_full_numeric_duplicates':[v for v in groups.values() if len(v)>1],
        'released_values_are_author_preprocessed':True,'cross_person_or_training_set_dedup_completed':False,
        'strict_training_nights_added':0,'clinical_supervision_windows_added':0,'new_TimeBase_inference':0})
    print(json.dumps({'records':len(rows),'nonmonotonic':[r['record'] for r in rows if r['nonincreasing_steps']],
                     'gapped':[r['record'] for r in rows if r['positive_gaps_above1_second']],'nominal_hours':sum(r['samples'] for r in rows)/3600}))

if __name__=='__main__':main()

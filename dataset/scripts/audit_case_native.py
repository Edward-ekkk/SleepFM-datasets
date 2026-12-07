"""Audit the fixed native CASE pilot, keeping original and processed variants distinct."""
import collections,hashlib,json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from case_native_reader import read_case_physiology,read_case_joystick


def clock_stats(t,fs):
    dt=np.diff(t)
    return {'first_source_seconds':float(t[0]),'last_source_seconds':float(t[-1]),'first_last_span_seconds':float(t[-1]-t[0]),
            'median_step_seconds':float(np.median(dt)),'min_step_seconds':float(dt.min()),'max_step_seconds':float(dt.max()),
            'nonincreasing_steps':int(np.sum(dt<=0)),'gaps_above_1_5_nominal':int(np.sum(dt>1.5/fs)),
            'effective_sampling_from_span_hz':float((len(t)-1)/(t[-1]-t[0]))}


def check_native_numeric(path,expected):
    # NumPy's ASCII fromfile tokenizer is separate from the line-oriented loadtxt path.
    direct=np.fromfile(path,dtype=np.float64,sep=' ')
    if direct.size!=expected.size or not np.array_equal(direct.reshape(expected.shape),expected,equal_nan=True):
        raise ValueError('Independent complete ASCII read differs')


def main():
    out=REPO/'dataset/catalog/two_tier/round020';m=json.loads((out/'CASE_download_manifest.json').read_text('utf8'))
    rows=[];hashes=collections.defaultdict(list)
    for f in m['files']:
        if not f['member'].endswith('_DAQ.txt'):continue
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];r=read_case_physiology(p);check_native_numeric(p,r['table'])
        subject=p.stem.removesuffix('_DAQ')
        jf=next(x for x in m['files'] if x['member'].endswith('/'+subject+'_joystick.txt'))
        jp=REPO/jf['cache_path'];assert sha(jp)==jf['sha256'];j=read_case_joystick(jp);check_native_numeric(jp,j['table'])
        channels=[]
        for name,v in r['signals'].items():
            finite=np.isfinite(v);digest=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[(name,digest)].append(subject)
            edge=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)];k=int(np.argmax(np.diff(edge)));a,b=int(edge[k]),int(edge[k+1])
            channels.append({'name':name,'samples':len(v),'finite_fraction':float(finite.mean()),
                             'min_volts':float(v[finite].min()) if finite.any() else None,'max_volts':float(v[finite].max()) if finite.any() else None,
                             'longest_equal_value_run_samples':b-a,'longest_equal_value_run_timestamp_seconds':float(r['time_seconds'][b-1]-r['time_seconds'][a]),
                             'values_sha256':digest})
        jt=j['time_seconds'];pt=r['time_seconds'];labelvalues=j['table'][:,1:]
        row={'subject':subject,'physiology_samples':len(pt),'physiology_clock':clock_stats(pt,1000),'channels':channels,
             'joystick_samples':len(jt),'joystick_clock':clock_stats(jt,20),
             'joystick_outside_physiology_span_samples':int(np.sum((jt<pt[0])|(jt>pt[-1]))),
             'joystick_raw_range':[float(np.nanmin(labelvalues)),float(np.nanmax(labelvalues))],
             'joystick_finite_fraction':float(np.isfinite(labelvalues).mean()),
             'joystick_outside_documented_26225_range':int(np.sum(np.abs(labelvalues)>26225)),
             'common_source_clock_span_seconds':max(0,float(min(pt[-1],jt[-1])-max(pt[0],jt[0]))),
             'independent_complete_numeric_file_comparison':True,'clinical_supervision_windows':0,
             'physiology_file_sha256':f['sha256'],'joystick_file_sha256':jf['sha256']}
        rows.append(row);print(json.dumps({'subject':subject,'physiology_samples':len(pt),'seconds':row['physiology_clock']['first_last_span_seconds'],'joystick_outside_span':row['joystick_outside_physiology_span_samples']}),flush=True)
    dump(out/'CASE_native_audit.json',{'status':'ACQUIRED_NATIVE_PILOT_PARTIAL_ONLY','records':rows,'participants_acquired':len(rows),
      'same_channel_value_duplicate_groups':[{'channel':k[0],'subjects':v} for k,v in hashes.items() if len(v)>1],
      'full_and_snippet_are_same_cohort':True,'processed_variants_not_counted_as_new_records':True,
      'full_training_dedup_completed':False,'strict_training_nights_added':0,'new_TimeBase_evaluations':0})


if __name__=='__main__':main()

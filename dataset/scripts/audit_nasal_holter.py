"""Quantify observed native plateaus without asserting unverified hardware failure."""
import collections,hashlib,json
import numpy as np
from scipy.io import loadmat
from nasal_holter_native_reader import read_nasal_holter
from stage_two_tier_payloads import REPO,dump,sha


def mask_runs(mask):
    x=np.flatnonzero(np.diff(np.r_[False,mask,False]));return [(int(a),int(b)) for a,b in zip(x[::2],x[1::2])]


def main():
    out=REPO/'dataset/catalog/two_tier/round007';m=json.loads((out/'NASAL_HOLTER_download_manifest.json').read_text('utf8'));assert not m['errors'];records=[];hashes=collections.defaultdict(list)
    for f in m['files']:
        p=REPO/f['cache_path'];assert sha(p)==f['sha256']
        if p.name!='All.mat':continue
        r=read_nasal_holter(p);v=r['source_columns'];cols=[];groups=[]
        for i in range(2):
            a=v[:,i];lo=float(a.min());hi=float(a.max());lower=mask_runs(a==lo);upper=mask_runs(a==hi)
            longlo=[x for x in lower if x[1]-x[0]>=2];longhi=[x for x in upper if x[1]-x[0]>=2]
            # A constant run of N equal differences corresponds to N+1 samples.
            flat=mask_runs(np.diff(a)==0);longflat=sorted([(a,b+1) for a,b in flat if b-a+1>=12],key=lambda x:x[1]-x[0],reverse=True)
            cols.append({'column_index_zero_based':i,'finite_fraction':float(np.isfinite(a).mean()),'min':lo,'max':hi,'samples_at_observed_min':int(np.sum(a==lo)),'samples_at_observed_max':int(np.sum(a==hi)),'min_plateau_runs_2plus_samples':len(longlo),'max_plateau_runs_2plus_samples':len(longhi),'longest_min_plateau_seconds_nominal':max([b-a for a,b in lower],default=0)/6,'longest_max_plateau_seconds_nominal':max([b-a for a,b in upper],default=0)/6,'longest_any_constant_run_seconds_nominal':max([b-a for a,b in longflat],default=0)/6,'top_constant_runs_half_open_samples':longflat[:5],'top_constant_runs_at_record_edge':[x==0 or y==len(a) for x,y in longflat[:5]]})
            groups.append({'column_index_zero_based':i,'observed_min_plateau_runs_half_open_samples':longlo,'observed_max_plateau_runs_half_open_samples':longhi})
        hh=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[hh].append(p.parent.name)
        comments=loadmat(p.with_name('comments.mat'),simplify_cells=True)['comments']
        records.append({'record_id':p.parent.name,'samples':len(v),'columns':2,'nominal_duration_seconds_N_over_fs':len(v)/6,'nominal_sampling_hz':6,'measured_clock_or_absolute_start_present':False,'channel_statistics':cols,'numeric_sha256':hh,'source_processing_flags':{k:comments[k] for k in ['CutEdge','ExcludeNap','UseSelfReportedTimings']},'observed_plateaus_are_candidates_not_hardware_clipping_or_disconnect_ground_truth':True,'strict_training_nights':0,'apnea_event_windows':0})
        dump(out/(p.parent.name+'_observed_plateau_intervals.json'),groups)
    report={'status':'THREE_COMPLETE_NASAL_RECORDS_READ_PARTIAL_ONLY','records':records,'whole_two_column_array_duplicate_groups':[v for v in hashes.values() if len(v)>1],'full_training_dedup_completed':False,'new_original_recordings_acquired':len(records),'new_strict_training_nights':0,'raw_rehosting_status':'HOLD_NO_EXPLICIT_REUSE_LICENSE','two_nasal_columns_are_not_nasal_vs_thermistor_pair':True,'source_sign_change_not_applied':True,'no_model_inference_performed':True}
    containment=[]
    for f in m['files']:
        p=REPO/f['cache_path']
        if p.name!='sleep.mat':continue
        a=read_nasal_holter(p.with_name('All.mat'))['source_columns'];s=read_nasal_holter(p)['source_columns'];anchor=min(60,len(s)-1);starts=np.flatnonzero(np.all(a==s[anchor],axis=1))-anchor;starts=starts[(starts>=0)&(starts+len(s)<=len(a))]
        matches=[int(n) for n in starts if np.array_equal(a[n:n+min(64,len(s))],s[:min(64,len(s))]) and np.array_equal(a[n:n+len(s)],s)]
        containment.append({'record_id':p.parent.name,'sleep_samples':len(s),'nominal_sleep_subset_duration_seconds':len(s)/6,'exact_contiguous_matches_in_All':matches,'sleep_subsets_are_not_new_records':True,'source_sleep_mask_is_not_PSG_staging_truth':True})
    dump(out/'NASAL_sleep_containment.json',containment)
    dump(out/'NASAL_HOLTER_native_audit.json',report);print(json.dumps({'records':len(records),'durations':[r['nominal_duration_seconds_N_over_fs'] for r in records],'max_plateaus_seconds':[[c['longest_max_plateau_seconds_nominal'] for c in r['channel_statistics']] for r in records]}),flush=True)


if __name__=='__main__':main()

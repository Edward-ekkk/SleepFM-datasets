"""Cross-check all acquired SpO2 samples against WFDB and the published ASCII copies."""
import collections,csv,hashlib,json,sys
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from osv_native_reader import read_osv

def main():
    sys.path.insert(0,str(REPO/'private_cache/reader_dependencies'))
    import wfdb
    out=REPO/'dataset/catalog/two_tier/round021';m=json.loads((out/'OSV_download_manifest.json').read_text('utf8'))
    base=REPO/'private_cache/two_tier_round021/OSV'
    participants=list(csv.DictReader((base/'participants.csv').open(encoding='utf8')))
    assert len({p['Record Name'] for p in participants})==len(participants)
    rows=[];hashes=collections.defaultdict(list)
    for f in m['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    for name in m['selected']:
        stem=base/name;r=read_osv(stem);s=r['signals'][0];d=s['digital'];v=s['values']
        independent=wfdb.rdrecord(str(stem),physical=False);pind=wfdb.rdrecord(str(stem),physical=True)
        assert np.array_equal(d,independent.d_signal[:,0]);assert np.allclose(v,pind.p_signal[:,0],atol=1e-10,equal_nan=True)
        txt=np.loadtxt(stem.with_suffix('.txt'));assert txt.shape==v.shape
        finite=np.isfinite(v)&np.isfinite(txt);err=float(np.max(np.abs(v[finite]-txt[finite])))
        quantization_tolerance=0.5001/s['gain']+1e-9
        text_matches=bool(np.isfinite(v).tolist()==np.isfinite(txt).tolist() and err<=quantization_tolerance)
        h=hashlib.sha256(txt.astype('<f8').tobytes()).hexdigest();hashes[h].append(name)
        edge=np.r_[0,np.flatnonzero(txt[1:]!=txt[:-1])+1,len(txt)];constant=int(np.max(np.diff(edge)))
        person=next(p for p in participants if p['Record Name']==name)
        rows.append({'record':name,'participant_number':person['Participant No'],'samples':len(v),'nominal_duration_seconds':r['duration_seconds'],
             'nominal_sampling_hz':1,'absolute_sample_timestamps_available':False,'header_checksum_verified':True,
             'independent_WFDB_digital_equal':True,'independent_WFDB_physical_equal':True,'WFDB_version':wfdb.__version__,
             'published_ASCII_agrees_within_half_LSB':text_matches,'max_ASCII_WFDB_error_SpO2_percentage_points':err,
             'half_LSB_tolerance':quantization_tolerance,'finite_fraction':float(np.isfinite(v).mean()),
             'published_ASCII_within_one_LSB':bool(err<=(1.00001/s['gain']+1e-9)),
             'maximum_difference_in_LSB':float(err*s['gain']),
             'minimum_SpO2_percent':float(np.nanmin(v)),'maximum_SpO2_percent':float(np.nanmax(v)),
             'outside0to100':int(np.sum((v<0)|(v>100))),'missing_WFDB_sentinel_count':int(np.sum(d==-32768)),
             'ASCII_outside0to100':int(np.sum((txt<0)|(txt>100))),
             'WFDB_outside0to100_beyond_one_LSB':int(np.sum((v < -1.00001/s['gain'])|(v > 100+1.00001/s['gain']))),
             'longest_constant_ASCII_run_samples':constant,'converted_digital_min':int(d.min()),'converted_digital_max':int(d.max()),
             'digital_range_extrema_not_hardware_clipping_proof':True,'ascii_full_values_sha256':h})
    result={'records_audited':len(rows),'records':rows,'exact_ASCII_value_duplicate_groups':[v for v in hashes.values() if len(v)>1],
        'multiple_formats_are_same_record':True,'all_ASCII_within_half_LSB':all(r['published_ASCII_agrees_within_half_LSB'] for r in rows),
        'all_ASCII_within_one_LSB':all(r['published_ASCII_within_one_LSB'] for r in rows),
        'training_set_or_person_dedup_completed':False,'strict_training_nights_added':0,'clinical_supervision_windows_added':0,'new_TimeBase_inference':0}
    dump(out/'OSV_native_audit.json',result)
    if len(rows)==3:dump(out/'OSV_fixed_pilot_audit.json',result)
    print(json.dumps({'records':len(rows),'ASCII_within_half_LSB':result['all_ASCII_within_half_LSB'],
        'hours':sum(r['nominal_duration_seconds'] for r in rows)/3600,'minmax':[[r['record'],r['minimum_SpO2_percent'],r['maximum_SpO2_percent']] for r in rows[:3]]}))

if __name__=='__main__':main()

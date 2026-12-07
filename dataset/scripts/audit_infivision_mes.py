"""Decode every binary float independently and retain unit/identity limitations."""
import hashlib
import json
import struct
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from infivision_mes_reader import read_mes


def main():
    out=REPO/'dataset/catalog/two_tier/round031'
    m=json.loads((out/'INFIVISION_download_manifest.json').read_text('utf8'));assert len(m['files'])==2
    rows=[];allframes=[];signal_hashes=[]
    for f in m['files']:
        path=REPO/f['cache_path'];body=path.read_bytes();assert sha(path)==f['sha256']
        r=read_mes(path);source=r['source_frames_float32'];n=len(source)
        independent=np.asarray(list(struct.iter_unpack('<256f',body)),dtype=np.float32)
        assert np.array_equal(source,independent,equal_nan=True)
        blocks={k:r[k] for k in ['measured_voltage_fields','injection_current_fields','injection_voltage_fields','reserved_fields']}
        hashes={hashlib.sha256(np.asarray(row,dtype='<f4').tobytes()).hexdigest() for row in r['measured_voltage_fields']}
        allframes.append(hashes)
        signal_hashes.append({hashlib.sha256(np.asarray(col,dtype='<f4').tobytes()).hexdigest() for col in r['measured_voltage_fields'].T})
        rows.append({'file':f['name'],'frames':n,'floats_per_frame':256,'bytes':len(body),
           'independent_complete_float32_decode_equal':True,
           'decoded_byte_order':'little-endian','byte_order_header_present':False,
           'nominal_frame_rate_hz':20,'nominal_N_over_rate_seconds':n/20,
           'nominal_first_last_seconds':[float(r['nominal_seconds'][0]),float(r['nominal_seconds'][-1])],
           'timestamp_fields_present':False,
           'blocks':{k:{'shape':list(v.shape),'finite_values':int(np.isfinite(v).sum()),
                         'zero_values':int((v==0).sum()),'min':float(v.min()),'max':float(v.max()),
                         'whole_float32_sha256':hashlib.sha256(np.asarray(v,dtype='<f4').tobytes()).hexdigest()}
                     for k,v in blocks.items()},
           'unique_complete_measurement_frames':len(hashes),
           'consecutive_identical_complete_measurement_frames':int(np.all(np.diff(r['measured_voltage_fields'],axis=0)==0,axis=1).sum()),
           'endianness_check_big_endian_nonfinite_values':int((~np.isfinite(np.frombuffer(body,dtype='>f4'))).sum()),
           'reported_hardware_excitation_mA':.7,'encoded_current_field_value':float(r['injection_current_fields'][0,0]),
           'current_field_units_or_scale_confirmed':False,
           'zero_injection_voltage_and_reserved_fields_not_interpreted_as_dropouts':True})
    report={'status':'COMPLETE_TWO_EXAMPLE_FILES_PARTIAL_EIT_ONLY','files':rows,
        'source_measurement_files':2,'independent_participant_count':None,
        'whole_file_sha256_distinct':len({x['sha256'] for x in m['files']})==2,
        'cross_file_identical_complete_measurement_frames':len(allframes[0]&allframes[1]),
        'cross_file_identical_measurement_channel_vectors':len(signal_hashes[0]&signal_hashes[1]),
        'file_count_not_confirmed_independent_clinical_record_count':True,
        'physical_units_not_independently_calibrated':True,'source_sampling_rate_not_clock_verified':True,
        'license_metadata':'CC-BY-4.0','description_license_wording':'Creative Commons Artistic License (nonstandard wording; metadata gives CC BY4.0)',
        'attached_reader_code_license':'EIDORS reader GPL version2or3; retained only in research cache, not relabelled under data license',
        'author_code_executed':False,'clinical_supervised_windows':None,'strict_training_nights_added':0,
        'existing_1475_repairs':0,'new_TimeBase_evaluations':0,
        'full_training_and_cross_dataset_person_dedup_completed':False}
    dump(out/'INFIVISION_native_audit.json',report)
    print(json.dumps({'status':report['status'],'files':len(rows),'frames_per_file':[x['frames'] for x in rows],
                      'identical_frames_between_files':report['cross_file_identical_complete_measurement_frames'],
                      'identical_channel_vectors':report['cross_file_identical_measurement_channel_vectors'],
                      'strict_admissions':0}),flush=True)


if __name__=='__main__':main()

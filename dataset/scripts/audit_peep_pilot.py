"""Validate fixed native/processed PEEP views and identify the rebuilt export clock."""
import collections,json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from peep_native_reader import read_native,read_processed
from audit_aeration_pilot import independent_numeric,value_stats,clock_stats


def main():
    out=REPO/'dataset/catalog/two_tier/round025';cache=REPO/'private_cache/two_tier_round025/PEEP'
    manifest=json.loads((out/'PEEP_download_manifest.json').read_text('utf8'))
    assert manifest['status']=='COMPLETE_FIXED3_PILOT'
    for f in manifest['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    rows=[];hashes=collections.defaultdict(list)
    for subject in [1,40,80]:
        paths=[cache/f'PQ_rawData/Subject{subject}_raw.csv',cache/f'PQ_rawData/Subject{subject}.csv',
               cache/f'Processed_Dataset/ProcessedData_Subject{subject:02d}.csv']
        raw=read_native(paths[0]);unit=read_native(paths[1]);processed=read_processed(paths[2])
        for p,record in zip(paths,[raw,unit,processed]):
            assert np.array_equal(record['source_matrix'],independent_numeric(p),equal_nan=True)
        a=raw['acquired_matrix'];b=unit['acquired_matrix'];c=processed['source_matrix']
        assert a.shape==b.shape and np.array_equal(a[:,0],b[:,0])
        pressure=((a[:,1:4]-.1*2**14)/(.8*2**14/2)-1)*70.306957829636
        revolutions=a[:,4:6]/4096;circumference=108+2*np.pi*(22-.15*np.floor(revolutions))*revolutions
        p_error=float(np.max(np.abs(pressure-b[:,1:4])));c_error=float(np.max(np.abs(circumference-b[:,4:6])))
        assert np.allclose(pressure,b[:,1:4],rtol=0,atol=1e-11) and np.allclose(circumference,b[:,4:6],rtol=0,atol=1e-10)
        offset=len(a)-len(c);assert offset>=0
        assert np.array_equal(b[offset:][:,[1,4,5]],c[:,[1,4,5]])
        # Source processing subtracts fixed offset corrections then derives Venturi flow.
        dp=(b[offset:,3]+.064)-(b[offset:,2]+.150);a1=np.pi*(.015/2)**2;a2=np.pi*(.010/2)**2
        flow=1000*.97*a2*np.sqrt(2*np.abs(dp)*98.0665/(1.225*(1-(a2/a1)**2)))
        flow=np.where(dp<0,flow,-flow);f_error=float(np.max(np.abs(flow-c[:,2])))
        assert np.allclose(flow,c[:,2],rtol=0,atol=1e-10)
        rebuilt=np.arange(len(c))/100+c[0,0];assert np.allclose(rebuilt,c[:,0],rtol=0,atol=1e-9)
        # Compare increments after removing each clock's initial offset; no repair is applied.
        native_elapsed=a[offset:,0]-a[offset,0];export_elapsed=c[:,0]-c[0,0]
        residual=native_elapsed-export_elapsed
        stat=value_stats(a[:,1:6]);hashes[stat['values_sha256']].append(subject)
        eit=processed['EIT_global_aeration'];indices=processed['algorithmic_inspiratory_indices']
        labels={}
        for name,v in indices.items():
            bound=len(c) if name.startswith('pressure') else len(eit['values'])
            labels[name]={'count':len(v),'noninteger_values':int((v!=np.rint(v)).sum()),
                          'values_outside1_to_N':int(((v<1)|(v>bound)).sum()),
                          'are_manual_apnea_events':False}
        rows.append({'subject':subject,'independent_complete_numeric_CSV_decode_equal':True,
          'raw_acquisition_clock':clock_stats(a[:,0]),'raw_acquired_values':stat,
          'raw_preallocated_tail_rows':raw['trailing_preallocated_rows'],
          'raw_pressure_ADC_rail_values':int(((a[:,1:4]==0)|(a[:,1:4]==16383)).sum()),
          'pressure_calibration_max_abs_error':p_error,'circumference_calibration_max_abs_error':c_error,
          'processed_source_offset_samples':offset,'processed_P_chest_abd_equals_native_slice':True,
          'flow_recalculation_max_abs_error':f_error,'processed_clock':clock_stats(c[:,0]),
          'processed_time_is_author_generated_100Hz_axis':True,
          'native_minus_processed_elapsed_max_abs_seconds':float(np.max(np.abs(residual))),
          'native_minus_processed_elapsed_at_end_seconds':float(residual[-1]),
          'EIT_clock':clock_stats(eit['time_seconds']),'EIT_layout_padding_rows':eit['trailing_layout_padding_rows'],
          'processed_all_values_finite':bool(np.isfinite(c).all()),'algorithmic_indices':labels,
          'clinical_supervision_windows':0,'timebase_training_ready':False,
          'existing_record_restored':subject==1,'new_participant_record_acquired':subject!=1})
        print(json.dumps({'subject':subject,'native_span':rows[-1]['raw_acquisition_clock']['span_seconds'],
                          'clock_residual_max':rows[-1]['native_minus_processed_elapsed_max_abs_seconds'],
                          'old_record_restored':subject==1}),flush=True)
    result={'status':'COMPLETE_FIXED3_PARTIAL_ONLY','records':rows,'pilot_people':3,'pilot_records':3,
            'existing_records_restored':1,'new_participant_records_downloaded':2,
            'CSV_files_independently_decoded':9,'same_native_five_channel_value_duplicate_groups':[v for v in hashes.values() if len(v)>1],
            'raw_calibrated_processed_versions_not_added_to_record_count':True,
            'raw_EIT_binary_not_acquired':True,'full_training_dedup_completed':False,
            'other_Canterbury_cohort_person_overlap_not_resolved':True,
            'strict_training_nights_added':0,'existing_1475_repairs':0,'new_TimeBase_inference':0}
    dump(out/'PEEP_native_audit.json',result)


if __name__=='__main__':main()

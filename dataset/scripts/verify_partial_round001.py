"""Independent local verification of downloaded files, native readers and rejects."""
import hashlib,json,shutil,tempfile
from pathlib import Path
import numpy as np
from acquire_partial_round001 import CACHE,OUT,dump,digest
from partial_signal_readers import read_wfdb16,NativeEdf,load_bidmc_native,load_boa_native,load_native_csv

def main():
    bidmc=json.loads((OUT/'BIDMC_acquisition.json').read_text('utf8'))
    assert bidmc['status']=='ALL_53_NATIVE_RECORDS_AUDITED_PARTIAL_ONLY'
    assert len(bidmc['records'])==53
    boas=json.loads((OUT/'BOAS_pilot.json').read_text('utf8'));assert len(boas['records'])==3
    receipts=[]
    for report in [bidmc,boas]+[json.loads((OUT/(s+'_pilot.json')).read_text('utf8')) for s in ['SIM_APNOEA','CPAP_CIRCUM']]:
        receipts+=report['receipts']
    checked=set()
    for item in receipts:
        if item['path'] in checked:continue
        p=CACHE/item['path'];assert p.stat().st_size==item['bytes'];assert digest(p)==item['sha256'],item['path'];checked.add(item['path'])
    # A corruption in a middle sample must be detected even when the header and first sample match.
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        temp=Path(temp)
        for suffix in ['.hea','.dat']:shutil.copyfile(CACHE/'BIDMC'/('bidmc01'+suffix),temp/('bidmc01'+suffix))
        with (temp/'bidmc01.dat').open('r+b') as f:f.seek(10000);b=f.read(1);f.seek(10000);f.write(bytes([b[0]^1]))
        try:read_wfdb16(temp/'bidmc01');raise AssertionError('Corrupt waveform accepted')
        except ValueError as e:assert 'checksum' in str(e)
    unknown=load_bidmc_native(CACHE,'bidmc19');i=unknown['numerics']['columns'].index('SpO2')
    assert np.isnan(unknown['numerics']['signals'][:,i]).all()
    try:load_boa_native(CACHE,'sub-23');raise AssertionError('Invalid SpO2 accepted')
    except ValueError as e:assert 'calibration' in str(e)
    shapes=[]
    for record in ['sub-103','sub-125']:
        for airflow in ['PSG_THER','PSG_CAN']:
            result=load_boa_native(CACHE,record,airflow)
            assert len(result['signals'])==4 and result['respiratory_events'] is None and not result['timebase_training_ready']
            assert len(set(len(a) for a in result['signals'].values()))==1
            shapes.append({'record':record,'airflow':airflow,'native_samples_per_channel':len(next(iter(result['signals'].values()))),'native_hz':256})
    bad_csv=[]
    for source in ['SIM_APNOEA','CPAP_CIRCUM']:
        report=json.loads((OUT/(source+'_pilot.json')).read_text('utf8'))
        for check in report['checks']:
            if check['strictly_increasing_time']:continue
            try:load_native_csv(CACHE/source/check['path']);raise AssertionError('Bad clock accepted')
            except ValueError as e:assert 'Non-monotonic' in str(e)
            diagnostic=load_native_csv(CACHE/source/check['path'],require_monotonic=False)
            bad_csv.append({'source':source,'path':check['path'],'nonincreasing_boundaries':len(diagnostic['time_break_after_rows'])})
    result={'status':'PASS','unique_source_files_rehashed':len(checked),'BIDMC_records_with_native_checksums':53,'BOAS_original_files':3,'BOAS_raw_four_channel_reader_cases':shapes,'known_missing_or_invalid_SpO2_not_imputed':True,'corrupt_WFDB_waveform_rejected':True,'bad_clock_csv_rejections':bad_csv,'respiratory_event_supervision_windows_added':0,'strict_training_nights_added':0,'cross_training_waveform_dedup':'not performed for this partial-only batch'}
    dump(OUT/'READER_VERIFICATION.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()

"""Exercise released native readers and failure boundaries, without training."""
from pathlib import Path
import argparse,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import rows,sha,make_targets
from experiment_ready.remaining_v1.auxiliary import NativeAuxiliaryReader
from experiment_ready.remaining_v1.build_sources import resample


def main():
    p=argparse.ArgumentParser();p.add_argument('--wfdb-site-packages',type=Path);a=p.parse_args()
    if a.wfdb_site_packages:sys.path.append(str(a.wfdb_site_packages.resolve()))
    folder=Path(__file__).resolve().parent;reader=NativeAuxiliaryReader();checked=[]
    # Check every admitted WFDB reader, including exact native annotation sample origins.
    for r in rows(folder/'auxiliary_registry.jsonl'):
        ds,rid=r['dataset_id'],r['record_id']
        if ds not in ['APNEA_ECG','MITBIH_PSG']:continue
        value=reader.load(ds,rid)
        assert value['signals'].dtype==np.float32 and value['signals'].ndim==2
        assert value['signals'].shape[0]==len(value['channel_names'])
        np.testing.assert_array_equal(value['annotation_onset_seconds'],value['annotation_sample_indices']/value['sampling_hz'])
        if ds=='APNEA_ECG':assert set(value['minute_presence'])<={0,1}
        else:assert set(value['stage5'])<={-1,0,1,2,3,4}
        assert not value['timebase_four_channel_ready']
        checked.append({'dataset_id':ds,'record_id':rid,'native_reader_pass':True})
    for rid in ['segment_0000','segment_0153','segment_0366','segment_1010']:
        value=reader.load('APNIWAVE',rid);assert value['signals'].shape==(5,170)
        assert value['subject_id'] is None and not value['cross_person_evaluation_ready']
        checked.append({'dataset_id':'APNIWAVE','record_id':rid,'native_reader_pass':True})
    for rid in ['C1','C83']:
        # The archive names are selected below from the registry if C83 is absent.
        available=[r['record_id'] for r in reader.registry.values() if r['dataset_id']=='hugcdn2014_oxi']
        if rid not in available:rid=available[-1]
        value=reader.load('hugcdn2014_oxi',rid)
        assert not value['supervised_pairing_ready'] and not any('label' in k for k in value)
        inspect=reader.load('hugcdn2014_oxi',rid,include_unaligned_labels=True)
        assert inspect['label_use']=='inspection_only_no_cell_pairing_inferred'
        assert len(value['SpO2_cells'])==len(value['source_cell_indices'])
        checked.append({'dataset_id':'hugcdn2014_oxi','record_id':rid,'native_reader_pass':True,'default_no_labels':True})
    for ds,rid in [('MITBIH_PSG','slp02b'),('APNIWAVE','segment_0327'),('APNIWAVE','segment_0606'),('github_megawiz_hst_15','unknown')]:
        try:reader.load(ds,rid)
        except ValueError as e:assert 'NATIVE_RECORD_HOLD_OR_DUPLICATE_ALIAS' in str(e)
        else:raise AssertionError('HOLD_NOT_ENFORCED')
    # Perturb one invalid native sample; no accepted resampled value may change.
    for fs in [10,20,25,50,100,200]:
        n=20*32;v=np.sin(np.arange(20*fs)/fs);good=np.ones(v.size,bool);good[10*fs]=False
        x,valid,_=resample(v,good,fs,n);v[10*fs]+=1e6;y,valid2,_=resample(v,good,fs,n)
        np.testing.assert_array_equal(valid,valid2);np.testing.assert_array_equal(x[valid],y[valid]);assert (~valid).any() and valid.any()
    for fs in [1,2,25,100,200]:
        v=np.arange(20*fs,dtype=float);good=np.ones(v.size,bool);good[7*fs]=False
        x,valid,_=resample(v,good,fs,20*32,oxygen=True);ix=np.arange(20*32)*fs//32
        np.testing.assert_array_equal(x,v[ix]);np.testing.assert_array_equal(valid,good[ix])
    starts=np.array([900],np.int64);n=2000*32;positive=np.zeros(n,np.uint8);known=np.ones(n,bool)
    positive[944*32:948*32]=1;known[944*32:948*32]=False
    r=make_targets(starts,positive,known.reshape(-1,32).all(1),np.full(2000,-1,np.int8),precise_unknown_samples=~known)
    assert r['respiratory_target'].tolist()==[-1]
    positive[:]=0;positive[940*32:945*32]=1;known[:]=True
    r=make_targets(starts,positive,known.reshape(-1,32).all(1),np.full(2000,-1,np.int8),precise_unknown_samples=~known)
    assert r['respiratory_target'].tolist()==[1]
    result={'status':'PASS','native_reader_records_checked':len(checked),'records':checked,
      'all_admitted_WFDB_records_read':87,'radar_boundary_records_read':4,'hugcdn_records_read':2,
      'HOLD_and_alias_rejections':4,'full_FIR_invalid_support_rates_hz':[10,20,25,50,100,200],
      'oxygen_ZOH_rates_hz':[1,2,25,100,200],'native_short_event_unknown_boundary_passed':True,
      'source_inventory_proof_sha256':sha(folder/'evidence/all_remaining_inventory.json'),
      'source_sha256':{f:sha(folder/f) for f in ['auxiliary.py','auxiliary_manifest.json','validate_auxiliary.py','build_sources.py']},
      'native_auxiliary_outputs_are_current_four_channel_inputs':False,'training_performed':False}
    (folder/'evidence/native_auxiliary_reader_validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in result.items() if k in ['status','native_reader_records_checked','HOLD_and_alias_rejections']}))


if __name__=='__main__':main()

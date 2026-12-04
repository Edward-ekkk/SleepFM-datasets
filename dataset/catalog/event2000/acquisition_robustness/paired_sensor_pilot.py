"""Compare both APSAA flow channels on the existing manual scoring clock for 20210919A.

Run from a checkout containing dataset/experiment_ready:

    python paired_sensor_pilot.py --dataset-root dataset --archive APSAA.zip --output paired_sensor_pilot.json

Supply your own copy of the publisher archive or an extracted directory. The sole
output contains aggregate metrics and hashes. No waveform is saved or downloaded.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
from csv import DictReader
from decimal import Decimal,ROUND_CEILING
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile
import zlib

import numpy as np

rid='20210919A'
# CRC32 values are from the public ZIP central directory. SHA256 values are from
# the complete members, including the thermal trace omitted from the old registry.
PUBLISHED_MEMBERS={
    '20210919A/20210919A_Flow_EG.csv': ('e051aa5b','703d937ff96e5904f8f3615b371a579e6e8cf25cfff6d5f11241a310e4ec282f'),
    '20210919A/20210919A_Thermistor_EG.csv': ('4ee6b88b','e2f1755b91431472923dd9fac25f1f968c9b906fb004b36d528b5fa85a4d0076'),
    '20210919A/20210919A_SpO2_EG.csv': ('4b7474a3','af8c632632a4d03c31c41b2d3113194dabf02b0c85ff3c27b88799322b260238'),
    '20210919A/20210919A_Thorax_EG.csv': ('c4ec07f5','02e1b03b7c1fba6901a934ac752c54a5562e4ee242544e064e7556867928bc9d'),
    '20210919A/20210919A_Abdomen_EG.csv': ('149ae9a3','9682902ee47db823b3d70315be26aa057846caa1baefad728c7bdad90c4a5e23'),
    '20210919A/20210919A_Annotations.csv': ('76d12743','b708cda6dae631fd418a16500ef16ac8e85d74e43ea56bc93d2eedefc00176c9'),
    'Polygraph_Sampling_Rates.csv': ('46fa5ed3','f66a458034744d8d063c004b52ed2bc0e5d5979c3b9bc0f13574783aef404958'),
}

def sha(raw): return hashlib.sha256(raw).hexdigest()
def pick(file): return next(r for r in map(json.loads,file.read_text(encoding='utf8').splitlines()) if r['record_id']==rid)
def ceil32(t): return int((Decimal(t)*32).to_integral_value(rounding=ROUND_CEILING))
def h(array,fmt): return sha(np.asarray(array,dtype=fmt).tobytes())
def nonconstant(array,starts):
    return np.array([np.ptp(array[s*32:(s+80)*32])>1e-9 for s in starts])

def run(dataset_root,read_member,output):
    sys.path.insert(0,str(dataset_root.resolve()))
    from experiment_ready.common import strict_starts,make_targets
    from experiment_ready.additional_v1.build_sources import normalization
    from experiment_ready.remaining_v1.build_sources import resample
    batch=dataset_root/'experiment_ready/event2000_apsaa_b002'
    registered=pick(batch/'registry.jsonl')
    anchors=pick(batch/'native_source_validation.jsonl')
    proof={r['member']:r['sha256'] for r in anchors['source_files']}
    def read(member):
        raw=read_member(member)
        crc,digest=PUBLISHED_MEMBERS[member]
        if f'{zlib.crc32(raw):08x}'!=crc or sha(raw)!=digest:
            raise ValueError(f'Publisher member digest mismatch: {member}')
        if member in proof and digest!=proof[member]:
            raise ValueError(f'Published source registry digest mismatch: {member}')
        return raw
    hz={k:int(v) for k,v in next(DictReader(io.StringIO(read('Polygraph_Sampling_Rates.csv').decode('utf-8-sig')))).items()}
    keys=['Flow_EG','Thermistor_EG','SpO2_EG','Thorax_EG','Abdomen_EG']
    arrays={}; metrics={}
    for name in keys:
        member=f'{rid}/{rid}_{name}.csv'
        raw=read(member); arr=np.loadtxt(io.BytesIO(raw),skiprows=1,ndmin=1)
        lengths=np.diff(np.r_[0,np.flatnonzero(np.diff(arr)!=0)+1,len(arr)])
        arrays[name]=arr
        metrics[name]=dict(hz=hz[name],native_samples=len(arr),duration_s=len(arr)/hz[name],
           finite_samples=int(np.isfinite(arr).sum()),unique_values=len(np.unique(arr)),
           longest_exact_constant_seconds=lengths.max()/hz[name],member_sha256=sha(raw),
           member_crc32=PUBLISHED_MEMBERS[member][0],array_float64_le_sha256=h(arr,'<f8'))
    raw_duration=min(Decimal(len(arrays[k]))/hz[k] for k in keys)
    dur=int(raw_duration); assert dur==registered['duration_seconds']
    n=dur*32; x={}; v={}
    for k in keys:
        a=arrays[k]; good=np.isfinite(a)
        if k=='SpO2_EG': good&=(a>1)&(a<=100)
        x[k],v[k],method=resample(a,good,hz[k],n,oxygen=k=='SpO2_EG')
        metrics[k]['resampling']=method
    raw=read(f'{rid}/{rid}_Annotations.csv')
    labels=np.zeros(n,np.uint8); known=np.ones(n,bool); counts=Counter(); tail=0
    for row in DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        hh,mm,ss=map(int,row['Start_Time'].split(':'))
        start=Decimal(hh*3600+mm*60+ss)
        length=Decimal(row['Duration']); end=start+length
        kind=row['Event_Name']; counts[kind]+=1
        pos=kind in {'Obstructive Apnea','Central Apnea','Mixed Apnea','Hypopnea'}
        lo,hi=max(0,ceil32(start)),min(n,ceil32(end))
        if pos or kind=='No Effort':
            if end>raw_duration:
                assert start>=dur-900
                known[lo:hi]=False;tail+=1
        if pos: labels[lo:hi]=1
        if kind=='No Effort' or (pos and length<5): known[lo:hi]=False
    assert counts==anchors['native_event_types']
    flow=['Flow_EG','Thermistor_EG']; comp={}; inputs={}; plans={}
    for k in flow:
        quartet=[k,*keys[2:]]
        out,valid,_=normalization(np.stack([x[name] for name in quartet]),np.stack([v[name] for name in quartet]))
        starts,_=strict_starts(valid,out)
        targets=make_targets(starts,labels,known.reshape(-1,32).all(axis=1),np.full(dur,-1,np.int8),precise_unknown_samples=~known)['respiratory_target']
        plans[k]=(starts,targets)
        inputs[k]=out
        within=(starts>=900)&(starts+80<=dur-900)
        assert within.all()
        comp[k]=dict(valid_80s_contexts=len(starts),valid_unique_center_seconds=10*len(starts),
          supervised=int((targets>=0).sum()),positive=int((targets==1).sum()),negative=int((targets==0).sum()),
          normalized_flow_sha256=h(out[0],'<f4'),input_start_seconds_sha256=h(starts,'<i8'),target_sha256=h(targets,'i1'),
          passing_contexts_with_nonconstant_flow=int(nonconstant(out[0],starts).sum()))
    normal=comp['Flow_EG']; assert normal['valid_80s_contexts']==registered['strict_inference_windows']
    assert [normal['negative'],normal['positive']]==registered['references'][0]['class_counts']
    ids,i,j=np.intersect1d(plans[flow[0]][0],plans[flow[1]][0],assume_unique=True,return_indices=True)
    y=plans[flow[0]][1][i]; assert np.array_equal(y,plans[flow[1]][1][j])
    # Verify that the three actual companion inputs and their normalization stay identical.
    assert np.array_equal(inputs[flow[0]][1:],inputs[flow[1]][1:],equal_nan=True)
    companion_hash=h(inputs[flow[0]][1:],'<f4')
    assert companion_hash==h(inputs[flow[1]][1:],'<f4')
    assert comp[flow[0]]['normalized_flow_sha256']!=comp[flow[1]]['normalized_flow_sha256']
    good=(y>=0); both_nc=nonconstant(inputs[flow[0]][0],ids)&nonconstant(inputs[flow[1]][0],ids)
    examples=[]
    for label in [0,1]:
        s=int(ids[np.flatnonzero((y==label)&both_nc)[0]])
        ap=inputs[flow[0]][0,s*32:(s+80)*32]
        th=inputs[flow[1]][0,s*32:(s+80)*32]
        assert np.isfinite(ap).all() and np.isfinite(th).all()
        examples.append(dict(window_start_s=s,center_s=[s+40,s+50],label=label,
                normalized_80s_pressure_sha256=h(ap,'<f4'),normalized_80s_thermal_sha256=h(th,'<f4'),
                paired_normalized_sample_correlation=float(np.corrcoef(ap,th)[0,1])))
    out=dict(schema='apsaa_same_record_paired_flow_feasibility_v1',dataset='APSAA',site='Dr. Sagaz Hospital, Jaén, Spain',
      acquisition_device='Embletta Gold',record_id=rid,prior_worklist_id='DC-fa376e4c8165',
      publication='https://doi.org/10.1186/s13636-025-00410-9',source='https://zenodo.org/records/14096541',
      original_inputs='Publisher ZIP CRCs verified for all five complete native signal CSVs, the manual annotation CSV and rates. Existing source SHA256 matched for the original pressure quartet and manual reference. Thermal is a newly inspected column from the same old night.',
      reuse='Anonymous, academic noncommercial research; raw/transformed trace files kept private under depositor-facing terms.',
      source_clock='Same released subject directory, shared elapsed sample-zero epoch of synchronized PG export. Individual native pre-export clock stamps and subsecond calibration are not supplied. No inferred clock shift.',
      complete_common_seconds=dur,minimum_exact_duration_s=str(raw_duration),source_files=metrics,manual_event_member_sha256=sha(raw),
      manual_source_event_counts=dict(counts),manual_apnea_hypopnea_total=sum(counts[k] for k in ['Obstructive Apnea','Central Apnea','Mixed Apnea','Hypopnea']),
      manual_label_provenance='RemLogic-assisted followed by manual annotation under medical supervision. Source README maps apnea/hypopnea scoring to nasal flow. The thermal comparison therefore uses a pressure-informed common reference.',
      terminal_reference_crossing_source_end_outside_retained_clock=tail,
      pressure_counts_match_frozen_registry=True,pressure_and_thermal_common_input_durations=comp,
      paired_valid_windows=len(ids),paired_known_label_windows=int(good.sum()),paired_positive=int((y==1).sum()),
      paired_negative=int((y==0).sum()),paired_unknown_targets=int((y<0).sum()),
      paired_nonoverlap_supervised_center_seconds=int(good.sum()*10),paired_known_windows_where_both_flows_vary=int((good&both_nc).sum()),
      companion_normalized_spo2_thor_abdo_byte_equal=True, companion_normalized_f32_le_sha256=companion_hash,
      paired_shared_starts_le_i64_sha256=h(ids,'<i8'),
      paired_shared_target_i8_sha256=h(y,'i1'),physical_signal_examples_summary_only=examples,
      definition='Provider-adapter finite-value and full FIR support checks, SpO2 in (1,100], 900 s end trims, 80 s context with 10 s stride. Times are seconds in the public synchronized export. Native ADC limits and device quality flags unavailable. Constant-record flow screening and per-window nonconstant results are reported separately.',
      evaluation_design='After source-level training-overlap clearance, freeze the same weights and threshold for both flows, preserve companion channels and central manual labels, evaluate paired predictions only on identical known target centers. Suppress single-night independent-patient inference. 10 Hz thermal and 50 Hz pressure differ in bandwidth as well as in sensor.',
      frozen_predictions_run=False,train_overlap_checked_here=False,new_source_count=0,new_original_nights=0,
      added_to_medium_17=False,new_experiment_ready_rows=0,public_raw_or_transformed_signals_included=False)
    output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print({k:out[k] for k in ['complete_common_seconds','paired_known_label_windows','paired_positive','paired_negative','paired_known_windows_where_both_flows_vary']})

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset-root',type=Path,required=True,help='Repository dataset directory containing experiment_ready.')
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--archive',type=Path,help='Original APSAA.zip from Zenodo record 14096541.')
    source.add_argument('--files-dir',type=Path,help='Extracted ZIP root, with Polygraph_Sampling_Rates.csv and the 20210919A directory.')
    parser.add_argument('--output',type=Path,required=True,help='Destination JSON file (summaries and digests only).')
    args=parser.parse_args()
    with ExitStack() as resources:
        if args.archive:
            read_member=resources.enter_context(zipfile.ZipFile(args.archive)).read
        else:
            def read_member(name):
                path=args.files_dir/name
                if not path.exists():
                    # Also accept individually fetched members from a flat local cache.
                    path=args.files_dir/name.replace('/','__')
                return path.read_bytes()
        run(args.dataset_root,read_member,args.output)

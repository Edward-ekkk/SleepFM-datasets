"""Full native pilot audit; this is NOT final TimeBase admission.

Verify every signal sample/checksum and every native event interval. Compare
WFDB stage changes against the complete original and corrected MATLAB masks.
The challenge's arousal target is never used as a respiratory event label.
"""
from pathlib import Path
from collections import Counter
import argparse,hashlib,io,json,sys,zipfile
import numpy as np
import h5py
from scipy.signal import welch
POSITIVE={'resp_centralapnea','resp_obstructiveapnea','resp_mixedapnea','resp_hypopnea'}
STAGE={'W':0,'N1':1,'N2':2,'N3':3,'R':4}
MAT_STAGE={'wake':0,'nonrem1':1,'nonrem2':2,'nonrem3':3,'rem':4,'undefined':-1}


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def read_stages(h,n):
    group=h['data/sleep_stages'];assert set(group)==set(MAT_STAGE)
    stage=np.full(n,-2,np.int8);total=np.zeros(n,np.uint8)
    for key,code in MAT_STAGE.items():
        x=group[key][:].reshape(-1);assert x.size==n and np.isin(x,[0,1]).all()
        total+=x;stage[x.astype(bool)]=code
    assert (total==1).all() and not (stage==-2).any(),'STAGE_MASKS_NOT_EXCLUSIVE_EXHAUSTIVE'
    return stage


def audit(root,rid,updated,output):
    import wfdb
    base=root/'training'/rid/rid;head=wfdb.rdheader(str(base));n=head.sig_len
    assert head.n_sig==13 and head.fs==200 and set(['AIRFLOW','SaO2','CHEST','ABD'])<=set(head.sig_name)
    assert head.fmt==['16']*13 and head.byte_offset==[24]*13
    p=Path(str(base)+'.mat');assert p.stat().st_size==24+n*13*2
    # Independent layout check: WFDB interleaved format16 and source MAT-v4 matrix.
    with p.open('rb') as f:header=np.frombuffer(f.read(20),dtype='<i4');variable=f.read(4)
    assert header.tolist()==[30,13,n,0,4] and variable==b'val\0','MAT_V4_HEADER_MISMATCH'
    raw=np.memmap(p,dtype='<i2',mode='r',offset=24,shape=(n,13))
    checks=(raw.sum(axis=0,dtype=np.int64)&65535).tolist();assert checks==[v&65535 for v in head.checksum]
    assert raw[0].tolist()==head.init_value
    channels=[];selected=[head.sig_name.index(name) for name in ['AIRFLOW','SaO2','CHEST','ABD']]
    probe=wfdb.rdrecord(str(base),sampto=min(n,12000),channels=selected).p_signal
    for k,i in enumerate(selected):
        physical=(raw[:,i].astype(np.float64)-head.baseline[i])/head.adc_gain[i]
        good=(raw[:,i]!=-32768)&np.isfinite(physical)
        # A declared conservative plausibility exclusion, not a claim that a
        # particular ADC value is a documented device missing-value code.
        if head.sig_name[i]=='SaO2':good&=(physical>1)&(physical<=100)
        else:good&=raw[:,i]!=32767
        np.testing.assert_array_equal(probe[:,k][good[:len(probe)]],physical[:len(probe)][good[:len(probe)]])
        assert good.any(),'NO_VALID_NATIVE_VALUES'
        q=np.quantile(physical[good],[0,.01,.5,.99,1]).tolist()
        entry={'source_channel':head.sig_name[i],'source_sampling_hz':200,'gain':head.adc_gain[i],'baseline':head.baseline[i],
          'unit':head.units[i],'native_samples':n,'valid_samples':int(good.sum()),'quantiles':q,
          'std_on_valid':float(physical[good].std()),'native_digital_sha256':hashlib.sha256(np.asarray(raw[:,i],dtype='<i2').tobytes()).hexdigest()}
        if head.sig_name[i]=='SaO2':
            entry['plausibility_mask']='physical percent in (1,100]; <=1 excluded, never interpolated or rescaled'
            entry['mask_is_not_verified_device_sentinel']=True
            entry['samples_at_or_below_percent_thresholds']={str(t):int((physical<=t).sum()) for t in [1,20,50]}
        if head.sig_name[i]!='SaO2':
            freq,power=welch(physical[:min(n,120000)],fs=200,nperseg=8192)
            entry['first10min_power_fraction_005_to2Hz']=float(power[(freq>=.05)&(freq<=2)].sum()/max(power.sum(),1e-30))
        channels.append(entry)
    ann=wfdb.rdann(str(base),'arousal');assert np.all(np.diff(ann.sample)>=0) and ann.sample.min()>=0 and ann.sample.max()<=n
    active={};events=[];changes=[]
    for s,note in zip(ann.sample.tolist(),ann.aux_note):
        if note in STAGE:changes.append((s,STAGE[note]));continue
        if note.startswith('('):
            label=note[1:];assert label not in active,'NESTED_SAME_TYPE_EVENT';active[label]=s
        elif note.endswith(')'):
            label=note[:-1];assert label in active,'CLOSE_WITHOUT_EVENT_START';start=active.pop(label);assert 0<=start<s<=n
            assert not label.startswith('resp_') or label in POSITIVE,'UNMAPPED_RESPIRATORY_EVENT'
            events.append({'native_type':label,'onset_sample200':start,'end_sample200':s,'positive':label in POSITIVE,
              'start_sample32':(start*4+24)//25,'end_sample32':(s*4+24)//25,'duration_seconds':(s-start)/200})
        else:raise ValueError('UNRECOGNIZED_ANNOTATION:'+note)
    assert not active and changes,'UNCLOSED_EVENT_OR_NO_STAGES'
    annotated=np.full(n,-1,np.int8)
    for index,(start,code) in enumerate(changes):
        end=changes[index+1][0] if index+1<len(changes) else n;annotated[start:end]=code
    with h5py.File(str(base)+'-arousal.mat','r') as h:
        old=read_stages(h,n)
        exact_stage_equal=bool(np.array_equal(annotated,old))
        one_sample_export_relation=bool(np.array_equal(old[:-1],annotated[1:]) and old[-1]==-1)
        first_scored_sample=changes[0][0]
        relation_after_scoring_start=bool(np.array_equal(old[first_scored_sample:-1],annotated[first_scored_sample+1:]) and old[-1]==-1)
        # Some MAT exports fill the pre-scoring prefix with a stage while WFDB
        # explicitly has no stage yet. Never infer a label in that prefix.
        # After the first WFDB stage, the complete 5ms relation must still hold.
        assert exact_stage_equal or one_sample_export_relation or relation_after_scoring_start,'UNEXPLAINED_STAGE_EXPORT_TIMELINE_MISMATCH'
        # Never silently shift either export. Native WFDB positions are relative
        # to sample0. All disagreement/undefined samples remain explicitly unknown
        # for downstream center-label and sleep coverage calculations.
        known=(annotated>=0)&(old>=0)&(annotated==old)
        old_arousal=h['data/arousals'][:].reshape(-1);assert old_arousal.size==n and np.isin(old_arousal,[-1,0,1]).all()
    name=rid+'-arousal.mat';assert name in updated.namelist();content=updated.read(name)
    with h5py.File(io.BytesIO(content),'r') as h:
        new=read_stages(h,n);np.testing.assert_array_equal(new,old)
        arousal=h['data/arousals'][:].reshape(-1);assert arousal.size==n and np.isin(arousal,[-1,0,1]).all()
    output.mkdir(parents=True,exist_ok=True)
    (output/(rid+'_native_intervals.jsonl')).write_text(''.join(json.dumps(v)+'\n' for v in events))
    np.savez_compressed(output/(rid+'_native_label_masks.npz'),wfdb_stage=annotated,mat_stage=old,label_known=known)
    return {'record_id':rid,'status':'NATIVE_PILOT_PASS_NOT_ADMITTED','native_fs':200,'duration_seconds':n/200,'all13_signal_checksums_pass':True,
      'all13_initial_values_pass':True,'MAT_v4_layout_pass':True,'four_channel_WFDB_physical_probe_pass':True,'channels':channels,
      'event_counts':dict(Counter(e['native_type'] for e in events)),'positive_events':sum(e['positive'] for e in events),
      'native_positive_events_shorter_than5s':sum(e['positive'] and e['duration_seconds']<5 for e in events),
      'WFDB_sleep_equals_all_original_MAT_samples':exact_stage_equal,'MAT_i_equals_WFDB_i_plus1_except_unknown_tail':one_sample_export_relation,
      'MAT_i_equals_WFDB_i_plus1_after_first_WFDB_stage':relation_after_scoring_start,
      'WFDB_unscored_prefix_samples_explicitly_unknown':first_scored_sample,
      'stage_export_disagreement_samples':int((annotated!=old).sum()),'label_known_samples':int(known.sum()),
      'disagreement_samples_never_silently_relabelled':True,'corrected_MAT_sleep_equals_all_original_samples':True,
      'corrected_arousal_samples_different':int((arousal!=old_arousal).sum()),'arousal_target_used_as_apnea_label':False,
      'undefined_sleep_samples':int((old==-1).sum()),'corrected_annotation_member_sha256':hashlib.sha256(content).hexdigest(),
      'source_file_sha256':{suffix:sha(Path(str(base)+suffix)) for suffix in ['.hea','.mat','.arousal','-arousal.mat']},
      'respiratory_sensor_identity_source':'Organizer paper10.22489/CinC.2018.049 identifies ABD/CHEST as respiration; website labels conflict recorded.',
      'airflow_transducer_type_independently_confirmed':False,'clinical_treatment_mix':'diagnostic/split-night/all-nightCPAP; per-record treatment timeline not yet established',
      'event_clock_reference':'original WFDB annotation sample0 at200Hz; half-open native intervals; no MATLAB-index shift applied',
      'clock_format_evidence':'https://wfdb.readthedocs.io/en/latest/io.html#module-wfdb.io.annotation',
      'CURRENT_window_math_checked':False,'cross_dataset_waveform_dedup_complete':False,'experiment_ready':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--wfdb-site-packages',type=Path);p.add_argument('--limit',type=int,default=3);a=p.parse_args()
    if a.wfdb_site_packages:sys.path.insert(0,str(a.wfdb_site_packages.resolve()))
    import wfdb
    root=a.root.resolve();output=a.output.resolve();assert 'experiment_ready' not in output.parts;output.mkdir(parents=True,exist_ok=True)
    expected={line.split(maxsplit=1)[1].lstrip('*'):line.split()[0] for line in (root/'SHA256SUMS.txt').read_text().splitlines()}
    selected=[r.split('/')[-1] for r in (root/'RECORDS').read_text().splitlines() if r.startswith('training/')][:a.limit]
    assert sha(root/'new-arousals.zip')==expected['new-arousals.zip'];results=[]
    with zipfile.ZipFile(root/'new-arousals.zip') as updated:
        for rid in selected:
            try:
                for suffix in ['.hea','.mat','.arousal','-arousal.mat']:
                    path='training/'+rid+'/'+rid+suffix;assert sha(root/path)==expected[path],'OFFICIAL_SOURCE_SHA256_MISMATCH'
                r=audit(root,rid,updated,output)
            except Exception as error:r={'record_id':rid,'status':'HOLD','error':type(error).__name__+': '+str(error),'experiment_ready':False}
            results.append(r);print(json.dumps({k:v for k,v in r.items() if k in ['record_id','status','error','positive_events','undefined_sleep_samples']}),flush=True)
    result={'status':'NATIVE_PILOT_PASS_NOT_ADMITTED' if all(r['status']=='NATIVE_PILOT_PASS_NOT_ADMITTED' for r in results) else 'PILOT_HAS_HOLD',
      'records':results,'records_checked':len(results),'numpy_version':np.__version__,'wfdb_version':wfdb.__version__,
      'audit_script_sha256':sha(Path(__file__)),'experiment_ready':False}
    (output/'pilot_validation.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':main()

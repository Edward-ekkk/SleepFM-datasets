"""Explicit native-modality readers; these outputs are NOT TimeBase four-lead inputs.

No channel synthesis, minute/epoch label upsampling, or automatic data split.
HuGCDN labels are returned only with an explicit unaligned-label inspection flag.
"""
from pathlib import Path
import io,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import rows,sha,require,relative_path


class NativeAuxiliaryReader:
    def __init__(self,dataset_root=None):
        self.root=Path(dataset_root).resolve() if dataset_root else Path(__file__).resolve().parents[2]
        self.folder=self.root/'experiment_ready/remaining_v1'
        self.manifest=json.loads((self.folder/'auxiliary_manifest.json').read_text(encoding='utf-8'))
        require(self.manifest['scope']=='native_auxiliary_only_not_current_four_channel','EXPLICIT_NATIVE_AUXILIARY_MANIFEST_REQUIRED')
        self.expected=self.manifest['source_file_sha256'];self.checked={}
        self._check('experiment_ready/remaining_v1/auxiliary_registry.jsonl')
        self.registry={(r['dataset_id'],r['record_id']):r for r in rows(self.folder/'auxiliary_registry.jsonl')}

    def _check(self,path):
        require(path in self.expected,'UNREGISTERED_NATIVE_SOURCE:'+path)
        p=relative_path(self.root,path);stamp=(p.stat().st_size,p.stat().st_mtime_ns)
        if self.checked.get(path)!=stamp:require(sha(p)==self.expected[path],'NATIVE_SOURCE_SHA_MISMATCH:'+path);self.checked[path]=stamp
        return p

    def load(self,dataset_id,record_id,*,include_unaligned_labels=False):
        require((dataset_id,record_id) in self.registry,'NATIVE_RECORD_HOLD_OR_DUPLICATE_ALIAS')
        r=self.registry[(dataset_id,record_id)]
        if dataset_id in ['APNEA_ECG','MITBIH_PSG']:
            require(not include_unaligned_labels,'UNALIGNED_LABEL_FLAG_ONLY_FOR_HUGCDN')
            import wfdb
            base='raw/'+dataset_id+'/'+record_id
            for suffix in ['.dat','.hea','.apn' if dataset_id=='APNEA_ECG' else '.st']:self._check(base+suffix)
            signal=wfdb.rdrecord(str(self.root/base));ann=wfdb.rdann(str(self.root/base),'apn' if dataset_id=='APNEA_ECG' else 'st')
            result={'signals':signal.p_signal.T.astype(np.float32),'sampling_hz':float(signal.fs),'channel_names':list(signal.sig_name),
                'annotation_sample_indices':ann.sample.copy(),'annotation_onset_seconds':ann.sample.astype(np.float64)/signal.fs,
                'source_group':r['source_group'],'timebase_four_channel_ready':False,'label_resolution_seconds':60 if dataset_id=='APNEA_ECG' else 30,
                'no_label_beyond_observed_annotation_imputed':True}
            if dataset_id=='APNEA_ECG':result.update(minute_presence=np.asarray([s=='A' for s in ann.symbol],np.int8),original_challenge_split=r['original_challenge_split'])
            else:
                stage={'W':0,'1':1,'2':2,'3':3,'4':3,'R':4};tokens=[s.strip().split() for s in ann.aux_note]
                result.update(stage5=np.asarray([stage.get(t[0],-1) if t else -1 for t in tokens],np.int8),epoch_event_tokens=[t[1:] for t in tokens],
                    exact_respiratory_event_intervals_available=False)
            return result
        if dataset_id=='APNIWAVE':
            a=self._check('raw/APNIWAVE/Multiple Distances Three Events.csv');b=self._check('raw/APNIWAVE/Labels Three Events.csv')
            index=int(record_id.split('_')[1]);x=np.loadtxt(a,delimiter=',',skiprows=1).reshape(1011,170,5)[index].T.astype(np.float32)
            y=np.loadtxt(b,delimiter=',',skiprows=1,dtype=np.int16)[index]
            require(x.shape==(5,170) and int(y)==r['label_code'],'RADAR_SHAPE_OR_LABEL_CHANGED')
            return {'signals':x,'sampling_hz':17,'range_bins':['Dist1','Dist2','Dist3','Dist4','Dist5'],'label':np.int64(y),
                    'subject_id':None,'cross_person_evaluation_ready':False,'timebase_four_channel_ready':False}
        require(dataset_id=='hugcdn2014_oxi','UNSUPPORTED_NATIVE_AUXILIARY_DATASET')
        import zipfile
        from scipy.io import loadmat
        p=self._check('raw/hugcdn2014_oxi/HuGCDN2014-OXI.zip')
        with zipfile.ZipFile(p) as z:
            rr=loadmat(io.BytesIO(z.read('RR/'+record_id+'.mat')),simplify_cells=True)['RR_notch_abs_pr_ada']
            spo=loadmat(io.BytesIO(z.read('SAT/'+record_id+'.mat')),simplify_cells=True)['SAT']
            result={'RR_cells':rr,'SpO2_cells':spo,'SpO2_sampling_hz':50,'source_cell_indices':np.arange(len(spo)),
                'source_group':r['source_group'],'adjacent_overlap_seconds':240,'supervised_pairing_ready':False,'timebase_four_channel_ready':False}
            if include_unaligned_labels:
                labels=loadmat(io.BytesIO(z.read('LABELS/'+record_id+'.mat')),simplify_cells=True)
                result.update(unaligned_native_30s_labels=labels['salida_man'],unaligned_native_60s_labels=labels['salida_man_1m'],label_use='inspection_only_no_cell_pairing_inferred')
            return result

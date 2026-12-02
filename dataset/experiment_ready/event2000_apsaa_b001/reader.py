"""Hash-bound NumPy windows for admitted public event2000 batches.

Each cohort domain and its native label reference must be explicitly chosen.
No new cohort supplies an admitted sleep/TST reference.
Inference reads only the signal payload and input_starts_seconds, never labels.
Unknown or unanchored targets are never converted to negative targets.
"""
from collections import OrderedDict
import json
from pathlib import Path
import sys
import numpy as np

_dataset_root=next(p for p in Path(__file__).resolve().parents if (p/'experiment_ready/common.py').is_file())
sys.path.insert(0,str(_dataset_root))
from experiment_ready.common import GEOMETRY, require, relative_path, rows, sha

PROTOCOL='event2000_source_rebuild_window_v1'


class Event2000WindowDataset:
    def __init__(self,registry,*,dataset_id,person_ids,mode,domain,reference=None,
                 dataset_root=None,payload_root=None,max_cached_records=2):
        self.root=Path(dataset_root).resolve() if dataset_root is not None else _dataset_root
        registry=Path(registry).resolve();require(registry.is_relative_to(self.root),'REGISTRY_OUTSIDE_DATASET')
        require(mode in ('supervised','inference'),'EXPLICIT_MODE_REQUIRED')
        require(dataset_id=='APSAA','UNKNOWN_DATASET')
        require(isinstance(person_ids,(list,tuple)) and person_ids and len(set(person_ids))==len(person_ids),'EXPLICIT_UNIQUE_PERSON_IDS_REQUIRED')
        require(isinstance(domain,str) and domain,'EXPLICIT_COHORT_DOMAIN_REQUIRED')
        require(type(max_cached_records) is int and max_cached_records>0,'POSITIVE_CACHE_LIMIT_REQUIRED')
        self.verified={};self.cache=OrderedDict();self.mode=mode;self.reference=reference;self.limit=max_cached_records
        admission=json.loads((registry.parent/'admission.json').read_text(encoding='utf-8'))
        require(admission['status']=='FINAL' and admission['protocol']==PROTOCOL,'FINAL_ADMISSION_REQUIRED')
        require(admission['publication_mode']=='official_source_rebuild_private_cache','SOURCE_REBUILD_ADMISSION_REQUIRED')
        require(payload_root is not None,'EXPLICIT_PRIVATE_PAYLOAD_CACHE_REQUIRED')
        self.payload_root=Path(payload_root).resolve()
        require(not self.payload_root.is_relative_to(self.root),'KEEP_LICENSED_PAYLOAD_OUTSIDE_PUBLIC_DATASET')
        manifest=relative_path(self.root,admission['payload_manifest_path'])
        require(sha(manifest)==admission['payload_manifest_sha256'],'PAYLOAD_MANIFEST_CHANGED')
        payloads=rows(manifest)
        self.private_payload_paths={p['path'] for p in payloads}
        require(len(self.private_payload_paths)==len(payloads),'DUPLICATE_PAYLOAD_MANIFEST_ENTRY')
        for p in self.private_payload_paths:relative_path(self.payload_root,p)
        rel=registry.relative_to(self.root).as_posix()
        require(rel in admission['registry_hashes'],'REGISTRY_NOT_HASH_BOUND')
        self._verify(rel,admission['registry_hashes'][rel])
        self.records=[r for r in rows(registry) if r['dataset_id']==dataset_id and r['person_group_id'] in person_ids]
        require({r['person_group_id'] for r in self.records}==set(person_ids),'SELECTED_PERSON_MISSING_FROM_REGISTRY')
        require(len({r['record_id'] for r in self.records})==len(self.records),'DUPLICATE_RECORD_VIEW')
        self.starts=[];self.targets=[];self.plan_indices=[];self.offsets=[0];self.class_counts=[0,0]
        for r in self.records:
            require(r['protocol']==PROTOCOL and r['registry_state']=='FINAL','FINAL_RECORD_REQUIRED')
            require(r['inference_ready'] is True,'INFERENCE_ON_HOLD')
            require(r['input_geometry']==GEOMETRY,'CURRENT_GEOMETRY_CHANGED')
            require(r['required_domain']==domain,'EXPLICIT_COHORT_DOMAIN_REQUIRED')
            for evidence in r['admission_evidence']:self._verify(evidence['path'],evidence['sha256'])
            require(r['signal_path'] in self.private_payload_paths and r['plan_path'] in self.private_payload_paths,'SIGNAL_OR_PLAN_NOT_IN_PRIVATE_MANIFEST')
            self._verify(r['signal_path'],r['signal_sha256']);self._verify(r['plan_path'],r['plan_sha256'])
            with np.load(self._file(r['plan_path']),allow_pickle=False) as p:
                start=p['input_starts_seconds'].copy()
                require(start.dtype.kind in 'iu' and len(start)==r['strict_inference_windows'],'INPUT_PLAN_CHANGED')
                require(np.all(start>=900) and np.all(start%10==0) and np.all(np.diff(start)>0)
                        and np.all(start+80<=r['duration_seconds']-900),'INVALID_SOURCE_WINDOW_GEOMETRY')
                if mode=='supervised':
                    require(r['event_training_ready'] is True and r['event_clock_ready'] is True,'SUPERVISION_CLOCK_OR_ADMISSION_ON_HOLD')
                    ref=self._reference(r)
                    require(ref['can_supervise_after_admission'] is True,'AUTOMATIC_PREFILL_IS_NOT_GOLD')
                    target=p[ref['array_prefix']+'respiratory_target'].copy()
                    known=p[ref['array_prefix']+'center_event_all_known']
                    require(np.isin(target,[-1,0,1]).all() and np.array_equal(known,target>=0),'UNKNOWN_LABEL_MASK_CHANGED')
                    require(int(known.sum())==ref['supervised_windows']
                            and [int((target==k).sum()) for k in [0,1]]==ref['class_counts'],'REFERENCE_TARGET_COUNTS_CHANGED')
                    indices=np.flatnonzero(known);y=target[indices].astype(np.int64)
                    self.class_counts=[self.class_counts[k]+int((y==k).sum()) for k in [0,1]]
                    self.targets.append(y)
                else:
                    require(reference is None,'INFERENCE_DOES_NOT_SELECT_A_LABEL_REFERENCE')
                    indices=np.arange(len(start));self.targets.append(None)
                self.starts.append(start[indices]);self.plan_indices.append(indices)
                self.offsets.append(self.offsets[-1]+len(indices))
        require(self.offsets[-1]>0,'NO_WINDOWS_FOR_SELECTED_REFERENCE')

    def _file(self,path):
        private=path in getattr(self,'private_payload_paths',set())
        return relative_path(self.payload_root if private else self.root,path)

    def _verify(self,path,digest):
        p=self._file(path);stat=p.stat();stamp=(stat.st_size,stat.st_mtime_ns,digest)
        if self.verified.get(path)!=stamp:
            require(sha(p)==digest,'PAYLOAD_SHA256_MISMATCH:'+path);self.verified[path]=stamp

    def _reference(self,r):
        require(isinstance(self.reference,str) and self.reference,'EXPLICIT_NATIVE_REFERENCE_REQUIRED')
        selected=[v for v in r['references'] if v['reference']==self.reference]
        require(len(selected)==1,'REFERENCE_NOT_AVAILABLE_FOR_RECORD')
        return selected[0]

    def __len__(self):return self.offsets[-1]

    def _locate(self,index):
        require(isinstance(index,(int,np.integer)) and 0<=index<len(self),'WINDOW_INDEX_OUT_OF_RANGE')
        k=int(np.searchsorted(self.offsets,index,side='right')-1)
        return k,int(index-self.offsets[k])

    def __getitem__(self,index):
        k,j=self._locate(index);r=self.records[k]
        if k not in self.cache:
            self._verify(r['signal_path'],r['signal_sha256'])
            with np.load(self._file(r['signal_path']),allow_pickle=False) as z:
                self.cache[k]=(z['x'],z['signal_valid_1s'])
            while len(self.cache)>self.limit:self.cache.popitem(last=False)
        self.cache.move_to_end(k);x,valid=self.cache[k];start=int(self.starts[k][j])
        require(x.dtype==np.float32 and list(x.shape)==r['normalized_shape'],'SIGNAL_GEOMETRY_CHANGED')
        require(valid[start:start+80].all(),'INVALID_SAMPLE_IN_CONTEXT')
        value=x[:,start*32:(start+80)*32].copy()
        require(value.shape==(4,2560) and np.isfinite(value).all(),'FINITE_FLOAT32_INPUT_REQUIRED')
        return (value,np.int64(self.targets[k][j])) if self.mode=='supervised' else value

    def metadata(self,index):
        k,j=self._locate(index);r=self.records[k];start=int(self.starts[k][j])
        return {'dataset_id':r['dataset_id'],'record_id':r['record_id'],'person_group_id':r['person_group_id'],
                'input_start_seconds':start,'target_interval_seconds':[start+40,start+50],
                'flow_modality':r['flow_modality'],'reference':self.reference,'protocol':PROTOCOL}

    def manual_sleep_coverage(self,record_id,*,reference):
        selected=[r for r in self.records if r['record_id']==record_id]
        require(len(selected)==1,'RECORD_NOT_SELECTED');r=selected[0]
        require(r['manual_sleep_reference_ready'] is True,'MANUAL_SLEEP_CLOCK_OR_ADMISSION_ON_HOLD')
        refs=[v for v in r['references'] if v['reference']==reference and v['can_supervise_after_admission']]
        require(len(refs)==1,'EXPLICIT_ADMITTED_CLINICAL_REFERENCE_REQUIRED')
        prefix=refs[0]['array_prefix']
        self._verify(r['plan_path'],r['plan_sha256'])
        with np.load(self._file(r['plan_path']),allow_pickle=False) as p:
            sleep=p[prefix+'center_manual_sleep_1s'].copy();known=p[prefix+'center_manual_sleep_known'].copy()
        require(np.array_equal(known,sleep>=0),'MANUAL_KNOWN_MASK_CHANGED')
        return {'reference':reference,'scope':'all signal-valid10s targets, not whole-night officialTST',
                'sleep_1s':sleep,'known_1s':known,'observed_target_seconds':int(sleep.size),
                'unknown_seconds':int((~known).sum()),'sleep_seconds_among_known':int((sleep==1).sum()),
                'TST_if_fully_known_seconds':int((sleep==1).sum()) if known.all() else None,
                'reference_role':'explicit admitted native reference only'}

    def close(self):self.cache.clear()

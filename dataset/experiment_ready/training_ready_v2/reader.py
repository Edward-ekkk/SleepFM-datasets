"""Training-policy gate around immutable source readers; no automatic cohort pooling."""
from pathlib import Path
import importlib.util,json,sys
import numpy as np
from .audit import sha,require

class TrainingWindowDataset:
    def __init__(self,*,dataset_id,record_ids,domain,dataset_root=None,payload_root=None,max_cached_records=2):
        self.root=Path(dataset_root).resolve() if dataset_root else Path(__file__).resolve().parents[2]
        folder=self.root/'experiment_ready/training_ready_v2'
        admission=json.loads((folder/'admission.json').read_bytes())
        require(admission['status']=='FINAL_TRAINING_V2','V2_ADMISSION_NOT_FINAL')
        for name in ('POLICY.json','registry.jsonl','source_technical_index.json','METRICS_VERIFICATION.json','audit.py','reader.py'):
            require(sha(folder/name)==admission['files_sha256'][name],'V2_FILE_CHANGED:'+name)
        require(isinstance(record_ids,(list,tuple)) and record_ids and len(set(record_ids))==len(record_ids),'EXPLICIT_UNIQUE_RECORD_IDS_REQUIRED')
        rows=[json.loads(line) for line in (folder/'registry.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
        selected=[r for r in rows if r['dataset_id']==dataset_id and r['record_id'] in record_ids]
        require({r['record_id'] for r in selected}==set(record_ids),'RECORD_NOT_TRAINING_READY_V2')
        require(all(r['training_ready_v2'] and r['required_domain']==domain for r in selected),'EXPLICIT_MATCHING_DOMAIN_REQUIRED')
        groups={}
        for r in selected:groups.setdefault((r['source_registry'],r['selected_reference']),[]).append(r)
        sys.path.insert(0,str(self.root))
        self.datasets=[];self.segments=[];self.offsets=[0];self.class_counts=[0,0]
        for (relative,reference),group in groups.items():
            registry=(self.root/relative).resolve();require(registry.is_relative_to(self.root),'SOURCE_REGISTRY_OUTSIDE_ROOT')
            source=registry.parent/'reader.py'
            require(sha(registry)==group[0]['source_registry_sha256'] and sha(registry.parent/'admission.json')==group[0]['source_admission_sha256'],'SOURCE_REGISTRY_OR_ADMISSION_CHANGED')
            require(sha(source)==group[0]['source_reader_sha256'],'SOURCE_READER_CHANGED')
            spec=importlib.util.spec_from_file_location('experiment_ready._v2_source_'+sha(source)[:16],source)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            kwargs=dict(dataset_id=dataset_id,person_ids=sorted({r['person_group_id'] for r in group}),mode='supervised',dataset_root=self.root,max_cached_records=max_cached_records)
            batch=group[0]['batch']
            if batch=='.':cls=module.WindowDataset
            elif batch=='additional_v1':cls=module.AdditionalWindowDataset;kwargs.update(reference=reference,allow_pressure_flow=True)
            elif batch=='remaining_v1':cls=module.RemainingWindowDataset;kwargs.update(reference=reference,domain=domain)
            else:
                cls=module.Event2000WindowDataset;kwargs.update(reference=reference,domain=domain)
                if dataset_id=='APSAA':
                    require(payload_root is not None,'APSAA_OFFICIAL_PRIVATE_REBUILD_REQUIRED');kwargs['payload_root']=Path(payload_root)
            base=cls(registry,**kwargs);self.datasets.append(base)
            wanted={r['record_id']:r for r in group};base_rows=base.rows if hasattr(base,'rows') else base.records
            found=set()
            for k,row in enumerate(base_rows):
                rid=row['record_id']
                if rid not in wanted:continue
                item=wanted[rid];length=int(base.offsets[k+1]-base.offsets[k])
                require(length==item['supervised_windows'],'V2_SOURCE_WINDOW_COUNT_CHANGED')
                actual=[int((base.targets[k]==i).sum()) for i in (0,1)]
                require(actual==[item['negative_windows'],item['positive_windows']],'V2_SOURCE_CLASS_COUNTS_CHANGED')
                self.segments.append((base,int(base.offsets[k]),item));self.offsets.append(self.offsets[-1]+length)
                self.class_counts=[self.class_counts[i]+actual[i] for i in (0,1)];found.add(rid)
            require(found==set(wanted),'SELECTED_RECORD_NOT_RETURNED_BY_SOURCE_READER')
        self.offsets=np.asarray(self.offsets,dtype=np.int64)
    def __len__(self):return int(self.offsets[-1])
    def _locate(self,index):
        require(isinstance(index,(int,np.integer)) and 0<=index<len(self),'WINDOW_INDEX_OUT_OF_RANGE')
        k=int(np.searchsorted(self.offsets,index,side='right')-1)
        base,start,item=self.segments[k];return base,start+int(index-self.offsets[k]),item
    def __getitem__(self,index):
        base,i,_=self._locate(index);return base[i]
    def metadata(self,index):
        base,i,item=self._locate(index);result=base.metadata(i)
        result.update(training_policy=item['policy_id'],source_record_key=item['record_key'])
        return result
    def close(self):
        for base in self.datasets:base.close()

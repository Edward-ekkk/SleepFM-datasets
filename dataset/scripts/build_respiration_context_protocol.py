"""Add the project's80s context -> middle[40,50)s secondwise protocol.
Boundary/unknown labels and invalid source signals remain explicitly masked.
"""
import hashlib,json
from pathlib import Path
import h5py,numpy as np
from respiration_insomnia_loader import ROOT,REGISTRY,resolve_record
OUT=ROOT/'qc/respiration_insomnia'
PROTOCOL={'context_seconds':80,'target_offset_seconds':[40,50],'target_seconds':10,'stride_seconds':10,'sampling_hz':32,
          'context_joint_signal_valid_fraction_min':.8,'target_usable_seconds_min':8,
          'sleepwake_second_label':'known only if all32 samples share the same mapped sleep/wake label; unknown/mixed transitions masked',
          'event_second_label':'binary known only if all32samples agree event/noevent; subtype known only if all32samples have same source subtype; mixed boundaries masked',
          'signal_second_valid':'at least80% of samples jointly valid across fourchannels',
          'event_definition':'Original source labels; no claim of currentAASM equivalence or clinicalAHI validity'}

def homogeneous(array):
    n=len(array)//32;v=array[:n*32].reshape(n,32);known=np.all(v==v[:,:1],axis=1)&(v[:,0]>=0)
    return np.where(known,v[:,0],-1).astype(np.int8),known

def main():
    rows=list(map(json.loads,REGISTRY.read_text(encoding='utf-8').splitlines()));total=0
    for r in rows:
        if r['alignment_status']!='accepted':continue
        path=resolve_record(r['subject_id'])
        with h5py.File(path,'r+') as h:
            stage=h['sleep_stage'][:];evt=h['respiratory_event_class'][:];joint=np.all(h['invalid_reason_mask'][:]==0,axis=0)
            sw=np.where(stage<0,-1,np.where(stage==0,0,1));sw1,swknown=homogeneous(sw);e1,eknown=homogeneous(evt);eb1,ebknown=homogeneous((evt>0).astype(np.int8))
            ns=len(sw1);frac=joint[:ns*32].reshape(ns,32).mean(axis=1);signalvalid=frac>=.8
            targetvalid=swknown&ebknown&signalvalid;starts=[]
            for s in range(0,ns-79,10):
                if frac[s:s+80].mean()>=.8 and targetvalid[s+40:s+50].sum()>=8:starts.append(s)
            fields={'sleepwake_1s':sw1,'event_subtype_1s':e1,'event_binary_1s':eb1,'sleepwake_known_1s':swknown,'event_subtype_known_1s':eknown,
                    'event_binary_known_1s':ebknown,'joint_signal_valid_1s':signalvalid,'joint_signal_valid_fraction_1s':frac.astype(np.float32),
                    'context80s_start_seconds':np.asarray(starts,dtype=np.int64)}
            for k,v in fields.items():
                if k in h:del h[k]
                h.create_dataset(k,data=v,compression='gzip',compression_opts=1)
            h.attrs['project_context_protocol_json']=json.dumps(PROTOCOL)
            r['context80s_windows']=len(starts);r['seconds_observed']=ns;r['secondwise_sleepwake_known']=int(swknown.sum());r['secondwise_event_binary_known']=int(ebknown.sum());r['context_protocol']=PROTOCOL
            total+=len(starts)
        sha=hashlib.sha256()
        with path.open('rb') as f:
            for b in iter(lambda:f.read(4*1024*1024),b''):sha.update(b)
        r['prepared_sha256']=sha.hexdigest();r['prepared_bytes']=path.stat().st_size
    REGISTRY.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    summary=json.loads((OUT/'adapter_summary.json').read_text(encoding='utf-8'));summary.update(bytes=sum(r.get('prepared_bytes',0) for r in rows),context80s_windows=total,project_protocol=PROTOCOL)
    (OUT/'adapter_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'accepted_records':70,'context80s_windows':total,'bytes':summary['bytes'],'protocol':PROTOCOL}),flush=True)
if __name__=='__main__':main()

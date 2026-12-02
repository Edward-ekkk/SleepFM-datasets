"""Project channel order, retained-record robust95, and explicit QC profiles."""
import hashlib,json,math
import h5py,numpy as np
from respiration_insomnia_loader import ROOT,REGISTRY,resolve_record
OUT=ROOT/'qc/respiration_insomnia'
def robust95(values):
    values=np.asarray(values,np.float64)
    if len(values)==0:return 0.,1.
    if len(values)==1:return float(values[0]),1.
    keep=max(2,int(math.floor(.95*len(values))));order=np.argsort(np.abs(values-values.mean()),kind='stable');selected=values[order[:keep]]
    return float(selected.mean()),max(float(selected.std(ddof=1)),1e-6)
def main():
    rows=list(map(json.loads,REGISTRY.read_text(encoding='utf-8').splitlines()));supervised=0;strict=0
    for r in rows:
        if r['alignment_status']!='accepted':continue
        path=resolve_record(r['subject_id'])
        with h5py.File(path,'r+') as h:
            x=h['signals'][:];valid=np.all(h['invalid_reason_mask'][:]==0,axis=0);statistics=valid.copy();statistics[:900*32]=False;statistics[-900*32:]=False
            reordered=x[[0,3,1,2]];pairs=[robust95(reordered[i,statistics]) if i!=1 else (0.,1.) for i in range(4)]
            norm={'method':'record_robust95_v1','source_code_reference':'baseline_reproduction/timebase_window_delivery_v1/inputs.py:70','fraction':.95,'ddof':1,'epsilon':1e-6,
                  'channel_order':['Flow','SpO2','Thor','Abdo'],'mean':[p[0] for p in pairs],'std':[p[1] for p in pairs],
                  'statistics_interval_seconds':[900,len(valid)/32-900],'statistics_valid_samples':int(statistics.sum()),'statistics_mask':'fourchannel jointly finite/QC-valid, independent of manual labels',
                  'SpO2':'divide by100 and clip0..1; zero-order held native4Hz samples','respiratory_output_clipping':False}
            ns=len(valid)//32;old=h['context80s_start_seconds'][:];masked=old[(old>=900)&(old+80<=ns-900)]
            validsec=valid[:ns*32].reshape(ns,32).all(axis=1);sums=np.r_[0,np.cumsum(validsec)]
            possible=np.arange(900,ns-900-79,10,dtype=np.int64);good=possible[(sums[possible+80]-sums[possible])==80]
            for name,values in [('context80s_project_supervised_start_seconds',masked),('context80s_project_strict_inference_start_seconds',good)]:
                if name in h:del h[name]
                h.create_dataset(name,data=values,compression='gzip',compression_opts=1)
            h.attrs['project_normalization_json']=json.dumps(norm)
            h.attrs['project_profile_note']='supervised masked windows require source labels; strict inference windows use only full80s signal QC, no manual staging. Bothtrim900s eachend.'
            r['normalization']=norm;r['project_supervised_context80s_windows']=len(masked);r['project_strict_inference_context80s_windows']=len(good);supervised+=len(masked);strict+=len(good)
        sha=hashlib.sha256()
        with path.open('rb') as f:
            for b in iter(lambda:f.read(4*1024*1024),b''):sha.update(b)
        r['prepared_sha256']=sha.hexdigest();r['prepared_bytes']=path.stat().st_size
    REGISTRY.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    s=json.loads((OUT/'adapter_summary.json').read_text(encoding='utf-8'));s.update(bytes=sum(r.get('prepared_bytes',0) for r in rows),project_channel_order=['Flow','SpO2','Thor','Abdo'],project_supervised_context80s_windows=supervised,project_strict_inference_context80s_windows=strict,
        normalization='retained record[900,duration-900) signal-QC-only robust95; SpO2/100 clipped0..1',inference_coverage_warning='Supervised window list uses source labels and must not be used to estimate inference coverage or TST. Strict inference list uses only signal QC.')
    (OUT/'adapter_summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'project_supervised_windows':supervised,'strict_inference_windows':strict,'bytes':s['bytes']}),flush=True)
if __name__=='__main__':main()

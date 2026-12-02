"""Add explicit event-only project indexes, fix metadata, then refresh hashes."""
import collections,hashlib,json,math
import h5py,numpy as np
from osasud_loader import ROOT,RESP,EVENT_CODES,resample_resp
OUT=ROOT/'qc/OSASUD'

def robust95(x):
    if len(x)<2:return (float(x[0]) if len(x) else 0.),1.
    selected=x[np.argsort(np.abs(x-x.mean()),kind='stable')[:max(2,int(math.floor(.95*len(x))))]]
    return float(selected.mean()),max(float(selected.std(ddof=1)),1e-6)

def main():
    registry=OUT/'patient_signal_label_qc.jsonl';rows=[json.loads(s) for s in registry.read_text().splitlines()]
    for r in rows:
        path=ROOT/'processed/OSASUD_native'/('patient_'+r['patient']+'.h5')
        with h5py.File(path,'r+') as h:
            n=len(h['timestamp_ns']);spo=h['scalar/SpO2_'][:];ok=np.isfinite(spo)&(spo>0)&(spo<=100)
            valid_group=h.require_group('scalar_valid')
            for name,source in h['scalar'].items():
                mask=ok if name=='SpO2_' else np.isfinite(source[:])
                if name in valid_group:valid_group[name][:]=mask
                else:valid_group.create_dataset(name,data=mask,compression='gzip',compression_opts=1)
            r['source_SpO2_nonfinite_or_outside_0_100_count']=int((~ok).sum())
            h.attrs['numeric_representation']='Native one-second arrays promoted to float64; finite source sensor integers in range 0..254 are exact. Source NaNs and row lengths retained. Fixed channel-specific lengths; no padding added. Native datasets are not normalized.'
            if 'project_event_auxiliary' in h:del h['project_event_auxiliary']
            p=h.create_group('project_event_auxiliary');resp=[];joint=ok.copy()
            for col,hz in RESP:
                v=h['waveforms/'+col+'/values'][:];joint&=np.isfinite(v).all(axis=1);resp.append(resample_resp(v,hz))
            events=h['labels/event'].asstr()[:];codes=np.asarray([EVENT_CODES.get(e,-1) for e in events],dtype=np.int8);known=codes>=0
            valid_samples=np.repeat(joint,32);valid_samples[:900*32]=False;valid_samples[-900*32:]=False
            pars=[robust95(v[valid_samples]) for v in resp]
            norm={'method':'record_robust95_v1','fraction':.95,'ddof':1,'epsilon':1e-6,
                  'channel_order':['Flow','SpO2','Thor','Abdo'], 'mean':[pars[0][0],0.,pars[1][0],pars[2][0]],
                  'std':[pars[0][1],1.,pars[1][1],pars[2][1]],'statistics_interval_seconds':[900,n-900],
                  'statistics_valid_samples':int(valid_samples.sum()),'statistics_mask':'all four channels valid; independent of event labels',
                  'SpO2':'native 1-Hz scalar held to 32 Hz, divide by100 then clip0..1',
                  'respiratory_output_clipping':False,'resampling':'scipy.resample_poly: Flow20->32Hz, Thor/Abdo10->32Hz'}
            p.attrs['normalization_json']=json.dumps(norm);p.attrs['event_codes_json']=json.dumps(EVENT_CODES)
            p.attrs['protocol_json']=json.dumps({'context_seconds':80,'target_interval_in_context':[40,50],'stride_seconds':10,'trim_each_end_seconds':900,
                'strict_inference':'entire 80s has all four channels valid; no event-label selection',
                'masked_event_auxiliary':'>=80% context seconds all-channel valid and >=1 valid event target second',
                'sleepwake':'all unknown; no sleep/TST or joint supervised targets',
                'AHI':'not available; event count divided by recording hours is not sleep AHI'})
            starts=np.arange(900,n-900-79,10,dtype=np.int64);cs=np.r_[0,np.cumsum(joint)];count=cs[starts+80]-cs[starts]
            strict=starts[count==80];target=joint&known;ts=np.r_[0,np.cumsum(target)]
            masked=starts[(count>=64)&((ts[starts+50]-ts[starts+40])>0)]
            for name,value in [('event_subtype_1s',codes),('event_known_1s',known),('four_channel_valid_1s',joint),
                               ('strict_inference_start_seconds',strict),('masked_event_auxiliary_start_seconds',masked)]:
                p.create_dataset(name,data=value,compression='gzip',compression_opts=1)
            r['project_event_auxiliary']={'strict_inference_context80s_windows':len(strict),'masked_event_auxiliary_context80s_windows':len(masked),
                'native_SpO2_hz':1,'event_known_seconds':int(known.sum()),'joint_signal_valid_seconds':int(joint.sum()),'sleepwake_known_seconds':0,
                'normalization':norm}
        sha=hashlib.sha256()
        with path.open('rb') as f:
            for b in iter(lambda:f.read(4*1024*1024),b''):sha.update(b)
        r['sha256']=sha.hexdigest();r['bytes']=path.stat().st_size
        print(json.dumps({'patient':r['patient'],'strict_windows':len(strict),'masked_event_windows':len(masked)}),flush=True)
    registry.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
    summary=json.loads((OUT/'qc_summary.json').read_text());summary.update(output_hdf5_bytes=sum(r['bytes'] for r in rows),
        strict_inference_usable_records=sum(r['project_event_auxiliary']['strict_inference_context80s_windows']>0 for r in rows),
        strict_inference_context80s_windows=sum(r['project_event_auxiliary']['strict_inference_context80s_windows'] for r in rows),
        masked_event_auxiliary_context80s_windows=sum(r['project_event_auxiliary']['masked_event_auxiliary_context80s_windows'] for r in rows),
        source_event_counts=dict(sum((collections.Counter(r['source_event_counts']) for r in rows),collections.Counter())),
        anomaly_event_label_disagreement_rows=sum(r['anomaly_event_label_disagreement_rows'] for r in rows),
        source_SpO2_nonfinite_or_outside_0_100_count=sum(r['source_SpO2_nonfinite_or_outside_0_100_count'] for r in rows),
        added_padding_samples=sum(a['added_padding_samples'] for r in rows for a in r['arrays'].values()),
        native_rates_hz={'PSG_Flow':20,'PSG_Thorax':10,'PSG_Abdomen':10,'SpO2(%)':1,'ECG_PPG':80},
        limitations=['Source mixed integer/float cells are promoted to float64, preserving NaNs and validity masks. Fixed native lengths; no padding added.',
        'Source respiratory and oximetry channels are directly present, but no sleep-stage/TST labels; event-only auxiliary use, not joint sleep training or clinical AHI.',
        'SpO2 is native1Hz, Flow20Hz and belts10Hz; 32Hz output is resampling, not new temporal resolution.',
        'Only nonfinite waveform values and invalid SpO2 percentage ranges are masked. Device-specific clipping/artifact rules are not independently established.',
        'Retain original source event definitions; do not assume current AASM equivalence.'])
    (OUT/'qc_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary),flush=True)

if __name__=='__main__':main()

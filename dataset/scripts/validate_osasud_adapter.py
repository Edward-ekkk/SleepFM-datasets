"""Read every native value/mask, check provenance samples and project loaders."""
import hashlib,json,mmap
import h5py,numpy as np
from osasud_loader import ROOT,RESP,EVENT_CODES,load_context,load_native,resample_resp
OUT=ROOT/'qc/OSASUD'

def validate():
    rows=[json.loads(s) for s in (OUT/'patient_signal_label_qc.jsonl').read_text().splitlines()]
    total=0;source_probes=0;context_probes=0;native_probes=0;per=[]
    with h5py.File(ROOT/'scratch/OSASUD/compact_index.h5','r') as idx, (ROOT/'scratch/OSASUD/numeric_payloads.bin').open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
        for r in rows:
            path=ROOT/'processed/OSASUD_native'/('patient_'+r['patient']+'.h5')
            sha=hashlib.sha256()
            with path.open('rb') as pf:
                for b in iter(lambda:pf.read(4*1024*1024),b''):sha.update(b)
            assert sha.hexdigest()==r['sha256'] and path.stat().st_size==r['bytes']
            with h5py.File(path,'r') as h:
                n=r['rows_one_second'];positions=h['source_row_index'][:]
                assert len(positions)==n and np.all(np.diff(positions)==1)
                assert np.all(np.diff(h['timestamp_ns'][:])==10**9)
                assert np.array_equal(h['timestamp_ns'][:],idx['timestamp_datetime/value'][positions])
                assert not h.attrs['sleep_stage_or_TST_available'] and not h.attrs['clinical_ahi_validated']
                for col,stats in r['arrays'].items():
                    g=h['waveforms/'+col];v=g['values'][:];ok=g['valid'][:]
                    assert np.array_equal(ok,np.isfinite(v))
                    assert v.shape==(n,stats['modal_samples_per_second'])
                    assert v.size==stats['source_values_checked'];total+=v.size
                    assert np.count_nonzero(~ok)==stats['source_nonfinite_count']
                    assert np.all(g['source_row_length'][:]==v.shape[1])
                    assert stats['added_padding_samples']==0
                    if ok.any():assert v[ok].min()==stats['min'] and v[ok].max()==stats['max']
                    src=idx[col];types=json.loads(src.attrs['dtype_codes_json'])
                    for local in sorted({0,n//2,n-1}):
                        global_row=int(positions[local]);count=int(src['count'][global_row]);dtype=np.dtype(types[src['dtypecode'][global_row]])
                        original=np.frombuffer(mm,dtype=dtype,count=count,offset=int(src['offset'][global_row]))
                        assert np.array_equal(v[local],original.astype(np.float64),equal_nan=True);source_probes+=1
                        del original
                    del v,ok
                for name,source in h['scalar'].items():
                    v=source[:];assert np.array_equal(v,idx[name+'/value'][positions],equal_nan=True)
                    expected=np.isfinite(v)
                    if name=='SpO2_':expected&=(v>0)&(v<=100)
                    assert np.array_equal(h['scalar_valid/'+name][:],expected)
                events=h['labels/event'].asstr()[:]
                assert np.array_equal(events,idx['event/value'].asstr()[positions])
                codes=np.asarray([EVENT_CODES.get(e,-1) for e in events],dtype=np.int8)
                assert np.array_equal(h['scalar/anomaly'][:],(codes>0).astype(float))
                p=h['project_event_auxiliary'];joint=h['scalar_valid/SpO2_'][:]
                for col,hz in RESP:joint&=h['waveforms/'+col+'/valid'][:].all(axis=1)
                assert np.array_equal(p['four_channel_valid_1s'][:],joint)
                starts=np.arange(900,n-900-79,10);c=np.r_[0,np.cumsum(joint)]
                expected=starts[c[starts+80]-c[starts]==80]
                assert np.array_equal(p['strict_inference_start_seconds'][:],expected)
                norm=json.loads(p.attrs['normalization_json'])
                assert norm['statistics_valid_samples']==int(joint[900:n-900].sum()*32)
                assert np.isfinite(norm['mean']).all() and np.isfinite(norm['std']).all() and min(norm['std'])>0
                fullresp=[resample_resp(h['waveforms/'+col+'/values'][:],hz) for col,hz in RESP]
                for profile,key in [('strict_inference','strict_inference_start_seconds'),('masked_event_auxiliary','masked_event_auxiliary_start_seconds')]:
                    length=len(p[key]);assert length>0
                    for i in sorted({0,length//2,length-1}):
                        loaded=load_context(r['patient'],i,profile=profile);s=loaded['context_start_seconds'];x=loaded['signals'];mask=loaded['valid_mask']
                        assert x.shape==(4,2560) and mask.shape==x.shape
                        assert loaded['channel_names']==['Flow','SpO2','Thor','Abdo']
                        assert np.isfinite(x[mask]).all() and np.isnan(x[~mask]).all()
                        assert not loaded['target_sleepwake_mask'].any() and not loaded['target_joint_mask'].any()
                        assert np.all(loaded['target_sleepwake']==-1)
                        if profile=='strict_inference':assert mask.all()
                        else:assert mask.all(axis=0).mean()>=.8
                        for j,ch in enumerate([0,2,3]):
                            expected=(fullresp[j][s*32:(s+80)*32]-norm['mean'][ch])/norm['std'][ch]
                            assert np.allclose(x[ch],expected,rtol=1e-12,atol=1e-12)
                        assert np.array_equal(loaded['target_event_subtype'],codes[s+40:s+50])
                        assert np.array_equal(loaded['target_event_binary_mask'],joint[s+40:s+50]&(codes[s+40:s+50]>=0))
                        context_probes+=1
                sample=load_native(r['patient'],n//2,80);assert sample['event'].shape==(80,)
                assert sample['waveforms']['PSG_Flow']['values'].shape==(80,20);native_probes+=1
                per.append({'patient':r['patient'],'native_samples_read':sum(a['source_values_checked'] for a in r['arrays'].values()),'sha256_matches':True,'all_checks_passed':True})
            print(json.dumps({'patient':r['patient'],'native_and_context_checks':'passed'}),flush=True)
    result={'files_fully_read':len(rows),'waveform_values_fully_read':total,'source_payload_probes':source_probes,
            'context_loader_checks':context_probes,'native_loader_checks':native_probes,
            'all_checks_passed':True,'every_file_sha256_matches_registry':True,
            'source_code_executed':False,'plain_pickle_load_used':False,'sleep_stage_or_TST_available':False,
            'clinical_ahi_validated':False,'training_performed':False,'files':per}
    (OUT/'adapter_full_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='files'}),flush=True)

if __name__=='__main__':validate()

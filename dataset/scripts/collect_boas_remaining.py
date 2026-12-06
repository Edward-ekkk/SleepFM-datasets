"""Continue the verified BOAS paired-airflow cohort, persisting every record.

Header/calibration failures do not stop other records. All output remains partial:
human sleep staging is never turned into apnea supervision.
"""
import concurrent.futures,csv,hashlib,json
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
from acquire_partial_round001 import fetch,digest,dump,CACHE,REPO
from partial_signal_readers import NativeEdf

OUT=REPO/'dataset/catalog/two_tier/round002'
NEEDED={'PSG_CAN','PSG_THER','PSG_SPO2','PSG_THOR','PSG_ABD'}

def header(row):
    r={'record':row['record'],'source_url':row['source_url'],'expected_bytes':row['full_object_bytes']}
    try:
        request=Request(row['source_url'],headers={'Range':f"bytes=0-{row['header_bytes']-1}",'If-Match':row['etag'],'User-Agent':'SleepFM-public-data-audit/1.0'})
        with urlopen(request,timeout=40) as response:
            if response.status!=206:raise ValueError('Expected bounded range response')
            blob=response.read(row['header_bytes']+1)
            if len(blob)!=row['header_bytes']:raise ValueError('Header extent mismatch')
            if response.headers.get('ETag')!=row['etag']:raise ValueError('Source ETag changed')
        h=hashlib.sha256(blob).hexdigest()
        if h!=row['header_sha256']:raise ValueError('Previously pinned source header changed')
        n=int(blob[252:256]);offset=256;fields={}
        for key,width in [('label',16),('transducer',80),('unit',8),('pmin',8),('pmax',8),('dmin',8),('dmax',8),('prefilter',80),('samples',8),('reserved',32)]:
            fields[key]=[blob[offset+i*width:offset+(i+1)*width].decode('ascii').strip() for i in range(n)];offset+=n*width
        bad=[];channels=[]
        for name in sorted(NEEDED):
            if name not in fields['label']:bad.append(name);continue
            i=fields['label'].index(name);valid=float(fields['pmax'][i])>float(fields['pmin'][i]) and int(fields['dmax'][i])>int(fields['dmin'][i])
            if not valid:bad.append(name)
            channels.append({'label':name,'physical_min':float(fields['pmin'][i]),'physical_max':float(fields['pmax'][i]),'calibration_valid':valid})
        r.update(status='PASS_PARTIAL_SIGNAL_DOWNLOAD_GATE' if not bad else 'HOLD_INVALID_CALIBRATION',invalid_required=bad,channels=channels,header_sha256=h)
    except Exception as e:r.update(status='HEADER_ERROR',error=f'{type(e).__name__}: {e}')
    return r

def collect(row):
    import mne
    receipts=[];path=CACHE/'BOAS'/row['source_path']
    rec=fetch(row['source_url'],path,expected_size=row['full_object_bytes'],etag=row['etag']);receipts.append(dict(rec,source='BOAS'))
    if digest(path,'md5')!=row['etag'].strip('"'):raise ValueError('Original full MD5 mismatch')
    base=row['source_path'].removesuffix('_eeg.edf')
    for suffix in ['_events.tsv','_events.json','_channels.tsv','_eeg.json']:
        name=base+suffix;receipts.append(dict(fetch('https://s3.amazonaws.com/openneuro.org/ds005555/'+name,CACHE/'BOAS'/name),source='BOAS'))
    channels=[]
    with NativeEdf(path) as edf:
        invalid=[label for label in edf.labels if edf.info(label)['pmax']<=edf.info(label)['pmin']]
        other=mne.io.read_raw_edf(str(path),exclude=invalid,preload=False,verbose='ERROR')
        try:
            for label in sorted(NEEDED):
                info=edf.info(label);digital=edf.read(label,digital=True);signal=edf.read(label);errors=[]
                for start in [0,len(signal)//2,len(signal)-256]:
                    v=other.get_data(picks=[label],start=start,stop=start+256)[0]
                    if info['units']=='uV':v*=1e6
                    errors.append(float(np.max(np.abs(v-signal[start:start+256]))))
                if max(errors)>1e-7:raise ValueError('Independent MNE sample mismatch')
                detail={**info,'samples':len(signal),'digital_sha256':hashlib.sha256(digital.astype('<i4').tobytes()).hexdigest(),'finite_fraction':float(np.isfinite(signal).mean()),'digital_min_fraction':float(np.mean(digital==info['dmin'])),'digital_max_fraction':float(np.mean(digital==info['dmax'])),'independent_MNE_max_error':max(errors)}
                if label=='PSG_SPO2':detail['fraction_in_50_to_100_percent']=float(np.mean((signal>=50)&(signal<=100)))
                channels.append(detail)
            duration=edf.duration_seconds
        finally:other.close()
    with (CACHE/'BOAS'/(base+'_events.tsv')).open(encoding='utf8',newline='') as f:stages=list(csv.DictReader(f,delimiter='\t'))
    last=0.;by_stage={}
    for stage in stages:
        start=float(stage['onset']);length=float(stage['duration'])
        if start<last-1e-7 or length<=0 or start+length>duration+1e-7:raise ValueError('Human stage axis invalid')
        last=start+length;label=stage['stage_hum'];by_stage[label]=by_stage.get(label,0)+length
    return {'record':row['record'],'status':'VERIFIED_PARTIAL_NATIVE_SIGNALS','duration_seconds':duration,'channels':channels,'manual_stage_seconds':by_stage,'manual_stage_rows':len(stages),'unlabelled_tail_seconds':duration-last,'source_EDF_sha256':rec['sha256'],'source_MD5_matches_pinned_ETag':True,'full_training_dedup_completed':False,'event_supervision_windows':0,'model_training_ready':False,'receipts':receipts}

def main():
    source=json.loads((REPO/'dataset/catalog/event2000/evidence/boas_all128_native_EDF_annotation_header_review.json').read_text('utf8'))
    remaining=[r for r in source['records'] if NEEDED.issubset({x['label'] for x in r['channels']}) and r['record'] not in ['sub-103','sub-125']]
    assert len(remaining)==17
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:heads=list(pool.map(header,remaining))
    dump(OUT/'BOAS_remaining17_headers.json',{'records':heads,'scope':'All 17 remaining paired-sensor candidates; header gate is not waveform QC or event admission.'})
    ids={r['record'] for r in heads if r['status']=='PASS_PARTIAL_SIGNAL_DOWNLOAD_GATE'}
    pending=[r for r in remaining if r['record'] in ids];results=[];errors=[]
    print(json.dumps({'remaining_candidates':17,'header_gate_pass':len(pending),'body_bytes_planned':sum(r['full_object_bytes'] for r in pending)}),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        jobs={pool.submit(collect,r):r['record'] for r in pending}
        for future in concurrent.futures.as_completed(jobs):
            try:
                result=future.result();results.append(result);print(json.dumps({'verified':result['record'],'hours':result['duration_seconds']/3600,'human_disconnect_seconds':result['manual_stage_seconds'].get('8',0)}),flush=True)
            except Exception as e:
                errors.append({'record':jobs[future],'error':f'{type(e).__name__}: {e}'});print(json.dumps(errors[-1]),flush=True)
            dump(OUT/'BOAS_expansion.json',{'status':'RUNNING','records':sorted(results,key=lambda x:int(x['record'].split('-')[1])),'errors':errors,'strict_training_nights_added':0})
            dump(OUT/'DOWNLOAD_MANIFEST.json',{'files':[x for r in results for x in r['receipts']],'license_by_source':{'BOAS':'CC0'},'training_admission':False})
    report=json.loads((OUT/'BOAS_expansion.json').read_text('utf8'));report['status']='SOURCE_BATCH_COMPLETE_CONTINUE_NEXT_TASK';dump(OUT/'BOAS_expansion.json',report)
    print(json.dumps({'source_batch_complete':True,'verified_new_nights':len(results),'errors':len(errors),'continue_next_worklist_task':True}),flush=True)

if __name__=='__main__':main()

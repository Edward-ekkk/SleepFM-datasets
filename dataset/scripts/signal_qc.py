"""Read every EDF signal sample and report physical and digital evidence."""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import pyedflib

def native_edf_qc(path, strict_error):
    """Decode standard 16-bit EDF after independent header/size checks.

    Some public exports violate optional EDF+ identity/header syntax. Preserve
    that error; never edit the source or silently discard a truncated payload.
    """
    import mne
    path=Path(path)
    with path.open('rb') as f:
        fixed=f.read(256)
        if fixed[:8].strip()!=b'0':raise ValueError('fallback supports only 16-bit EDF')
        header_bytes=int(fixed[184:192]);records=int(fixed[236:244]);seconds=float(fixed[244:252]);n=int(fixed[252:256])
        raw_header=f.read(header_bytes-256)
    cursor=0
    def field(width,convert=str):
        nonlocal cursor
        a=[convert(raw_header[cursor+i*width:cursor+(i+1)*width].decode('latin-1').strip()) for i in range(n)]
        cursor+=n*width;return a
    labels=field(16);field(80);units=field(8);pmin=field(8,float);pmax=field(8,float);dmin=field(8,int);dmax=field(8,int);field(80);counts=field(8,int);field(32)
    assert seconds>0 and all(x>0 for x in counts)
    total=sum(counts);size=path.stat().st_size
    assert size>=header_bytes and (size-header_bytes)%(total*2)==0,'incomplete EDF data record'
    inferred=(size-header_bytes)//(total*2)
    assert records in [-1,inferred],'EDF header/payload record count mismatch'
    records=inferred
    mm=np.memmap(path,dtype='<i2',mode='r',offset=header_bytes,shape=(records,total))
    independent=mne.io.read_raw_edf(path,preload=False,verbose='error')
    channels=[];fingerprint=hashlib.sha256();offset=0
    for i,label in enumerate(labels):
        raw=np.asarray(mm[:,offset:offset+counts[i]]).reshape(-1);offset+=counts[i]
        if label=='EDF Annotations':continue
        x=(raw.astype(np.float64)-dmin[i])*(pmax[i]-pmin[i])/(dmax[i]-dmin[i])+pmin[i]
        fs=counts[i]/seconds;digest=hashlib.sha256(raw.astype('<i4').tobytes()).hexdigest()
        finite=np.isfinite(x);sample_count=len(x)
        row={'index':i,'name':label,'unit':units[i],'sampling_hz':fs,'samples':sample_count,'duration_seconds':sample_count/fs,
             'finite_fraction':float(finite.mean()),'minimum':float(x.min()),'maximum':float(x.max()),'mean':float(x.mean()),'std':float(x.std()),
             'consecutive_equal_fraction':float(np.count_nonzero(np.diff(raw)==0)/(sample_count-1)),
             'digital_saturation_fraction':float(np.mean((raw==dmin[i])|(raw==dmax[i]))),'all_constant':bool(x.min()==x.max()),
             'digital_samples_sha256':digest,'physical_min':pmin[i],'physical_max':pmax[i],'digital_min':dmin[i],'digital_max':dmax[i]}
        if 'spo2' in label.lower().replace(' ','') or 'sao2' in label.lower():
            row.update(spo2_outside_0_100_fraction=float(np.mean((x<0)|(x>100))),spo2_zero_fraction=float(np.mean(np.abs(x)<1e-8)))
        if fs==independent.info['sfreq']:
            factor={'uv':1e-6,'µv':1e-6,'μv':1e-6,'mv':1e-3,'v':1}.get(units[i].lower(),1.)
            errors=[]
            for start in [0,max(0,sample_count//2-5),max(0,sample_count-10)]:
                expected=independent.get_data(picks=[label],start=start,stop=start+10)[0]
                errors.append(float(np.max(np.abs(expected-x[start:start+10]*factor))))
            row['mne_crosscheck_max_abs_error_SI']=max(errors)
            assert np.allclose(max(errors),0,atol=1e-8),'independent MNE decode mismatch'
        channels.append(row)
        fingerprint.update(json.dumps({k:row[k] for k in ['name','unit','sampling_hz','samples','physical_min','physical_max','digital_min','digital_max','digital_samples_sha256']},sort_keys=True).encode())
    return {'decoder':'native_EDF16_with_MNE_crosscheck','strict_edflib_error':str(strict_error),'full_signal_payload_decoded':True,
            'file_duration_seconds':records*seconds,'start_datetime':str(independent.info['meas_date']),'channels':channels,
            'edf_annotations':[{'onset':float(t),'duration':float(d),'text':str(v)} for t,d,v in zip(independent.annotations.onset,independent.annotations.duration,independent.annotations.description)],
            'canonical_signal_sha256':fingerprint.hexdigest(),'all_channels_duration_match':True,'all_samples_finite':all(c['finite_fraction']==1 for c in channels),
            'constant_channels':[c['name'] for c in channels if c['all_constant']]}

def edf_qc_with_fallback(path):
    try:return edf_qc(path)
    except Exception as exc:return native_edf_qc(path,exc)

def edf_qc(path):
    path=Path(path);channels=[];fingerprint=hashlib.sha256()
    with pyedflib.EdfReader(str(path)) as reader:
        duration=float(reader.file_duration)
        for i in range(reader.signals_in_file):
            h=reader.getSignalHeader(i);count=int(reader.getNSamples()[i]);fs=float(reader.getSampleFrequency(i))
            digest=hashlib.sha256();valid=0;total=0.;squares=0.;low=math.inf;high=-math.inf;equal=0;saturation=0;last=None;zero=0;outside=0
            for start in range(0,count,2**20):
                raw=reader.readSignal(i,start,min(2**20,count-start),digital=True)
                assert len(raw)==min(2**20,count-start),'truncated decoded channel'
                digest.update(raw.astype('<i4',copy=False).tobytes())
                saturation+=int(np.count_nonzero((raw==h['digital_min'])|(raw==h['digital_max'])))
                equal+=int(np.count_nonzero(np.diff(raw)==0))+(int(raw[0]==last) if last is not None and len(raw) else 0)
                if len(raw):last=raw[-1]
                x=(raw.astype(np.float64)-h['digital_min'])*(h['physical_max']-h['physical_min'])/(h['digital_max']-h['digital_min'])+h['physical_min']
                finite=x[np.isfinite(x)];valid+=len(finite)
                if len(finite):
                    total+=float(finite.sum());squares+=float(np.dot(finite,finite));low=min(low,float(finite.min()));high=max(high,float(finite.max()))
                    zero+=int(np.count_nonzero(np.abs(finite)<1e-8));outside+=int(np.count_nonzero((finite<0)|(finite>100)))
            mean=total/valid if valid else None
            item={'index':i,'name':h['label'],'unit':h['dimension'],'sampling_hz':fs,'samples':count,'duration_seconds':count/fs,
                  'finite_fraction':valid/count if count else None,'minimum':low if valid else None,'maximum':high if valid else None,
                  'mean':mean,'std':math.sqrt(max(0.,squares/valid-mean**2)) if valid else None,
                  'consecutive_equal_fraction':equal/(count-1) if count>1 else None,'digital_saturation_fraction':saturation/count if count else None,
                  'all_constant':low==high,'digital_samples_sha256':digest.hexdigest(),
                  'physical_min':h['physical_min'],'physical_max':h['physical_max'],'digital_min':h['digital_min'],'digital_max':h['digital_max']}
            if 'spo2' in h['label'].lower().replace(' ','') or 'sao2' in h['label'].lower():
                item.update(spo2_outside_0_100_fraction=outside/count if count else None,spo2_zero_fraction=zero/count if count else None)
            channels.append(item)
            fingerprint.update(json.dumps({k:item[k] for k in ['name','unit','sampling_hz','samples','physical_min','physical_max','digital_min','digital_max','digital_samples_sha256']},sort_keys=True).encode())
        onset,ann_duration,description=reader.readAnnotations()
        annotations=[{'onset':float(t),'duration':float(d),'text':str(v)} for t,d,v in zip(onset,ann_duration,description)]
        start_datetime=reader.getStartdatetime().isoformat()
    return {'decoder':'pyedflib','full_signal_payload_decoded':True,'file_duration_seconds':duration,'start_datetime':start_datetime,
            'channels':channels,'edf_annotations':annotations,'canonical_signal_sha256':fingerprint.hexdigest(),
            'all_channels_duration_match':all(abs(c['duration_seconds']-duration)<1e-6 for c in channels),
            'all_samples_finite':all(c['finite_fraction']==1 for c in channels),'constant_channels':[c['name'] for c in channels if c['all_constant']]}

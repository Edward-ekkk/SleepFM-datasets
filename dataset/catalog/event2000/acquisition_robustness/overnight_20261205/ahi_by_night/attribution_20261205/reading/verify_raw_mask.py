"""Check the actual native-to-32 Hz validity logic with an independent integer FIR-support calculation."""
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_CEILING

from raw_recheck import BASE, CONFIG, DS, MODES, OBJECTS, OV, ET, Fraction, get_cache, header, json, np, read_json


def audit_masks():
    roster=read_json(OV/'athens/roster.json')['records']
    # One representative per frozen input-adapter version (including gap/recovery variants).
    selected=[next(r for r in roster if r['native_adapter']==a) for a in sorted({r['native_adapter'] for r in roster})]
    report=Counter();n_by_channel=Counter();failures=Counter()
    for row in selected:
        rid=row['record_id'];reg=next(r for r in map(json.loads,(DS/'experiment_ready'/row['batch']/'registry.jsonl').read_bytes().splitlines()) if r['record_id']==rid)
        caches={m:get_cache(row,reg,m) for m in MODES};files=reg['source_files'];rml,=[f for f in files if f['source_path'].lower().endswith('.rml')]
        doc=ET.fromstring((OBJECTS/(rml['official_md5']+'.rml')).read_bytes());ses,=doc.findall('.//{*}Session');origin=datetime.fromisoformat(ses.findtext('{*}RecordingStart'));total=int(ses.findtext('{*}Duration'));disk=np.zeros(total,bool)
        invalid_by_number={}
        for e in doc.findall('.//{*}Events/{*}Event'):
            if e.get('Type')=='ChannelFail':
                s=Decimal(e.get('Start'));end=s+Decimal(e.get('Duration'));idx=int(e.find('{*}ChannelFail').get('EdfSignal'));invalid_by_number.setdefault(idx,[]).append((s,end))
        for entry in [f for f in files if f['source_path'].lower().endswith('.edf')]:
            p=OBJECTS/(entry['official_md5']+'.edf');d,nr,sec,counts,hsize,start,mapping=header(p);off=int((start-origin).total_seconds());length=int(nr*sec);disk[off:off+length]=True
            mm=np.memmap(p,mode='r',dtype='<i2',offset=hsize,shape=(nr,int(counts.sum())));beg=np.r_[0,np.cumsum(counts)];outidx=np.arange(32*length)
            for key,i in mapping.items():
                raw=mm[:,beg[i]:beg[i+1]].reshape(-1);pmin,pmax,dmin,dmax=[float(d[k][i]) for k in (3,4,5,6)];rate=Fraction(int(counts[i]),1)/Fraction(str(sec));fs=Decimal(rate.numerator)/Decimal(rate.denominator)
                if key=='SpO2':
                    phys=pmin+(raw.astype('f8')-dmin)*(pmax-pmin)/(dmax-dmin);bad=(phys<=1)|(phys>100)
                else:bad=(raw==dmin)|(raw==dmax)
                for a,b in invalid_by_number.get(i,[]):
                    first=max(0,int(((a-off)*fs).to_integral_value(rounding=ROUND_CEILING)));end=min(len(raw),int(((b-off)*fs).to_integral_value(rounding=ROUND_CEILING)))
                    if first<end:bad[first:end]=True;failures[key]+=1
                if key=='SpO2':valid=~bad[outidx*rate.numerator//(32*rate.denominator)]
                else:
                    ratio=32/rate;up,down=ratio.numerator,ratio.denominator
                    if up==down:valid=~bad
                    else:
                        half=10*max(up,down)
                        first=np.clip(-(-(outidx*down-half)//up),0,len(raw));end=np.clip((outidx*down+half)//up+1,0,len(raw))
                        cum=np.r_[0,np.cumsum(bad,dtype='i4')];valid=cum[first]==cum[end];valid[:64]=False;valid[-64:]=False
                channel={'Pressure':0,'Thermistor':0,'SpO2':1,'Effort THO':2,'Effort ABD':3}[key]
                for m in (MODES if channel else (key,)):
                    actual=caches[m][1][channel,off*32:(off+length)*32];assert np.array_equal(valid,actual),(key,int((valid!=actual).sum()))
                    n_by_channel[key]+=int(len(valid));report['matched_32hz_validity_samples']+=len(valid)
            report['original_edf_segments']+=1
        if not disk.all():
            for m in MODES:assert not caches[m][1].reshape(4,total,32)[:,~disk,:].any()
        report['raw_nights']+=1;report['source_gap_seconds']+=int((~disk).sum())
    return dict(sample=dict(report),per_channel_validity_samples=dict(n_by_channel),source_channel_failure_intersections_with_files=dict(failures),
                rule='Use native rails for flow/belts, calibrated oxygen outside (1,100], per-channel RML failures, full antialias-filter footprint and two-second per-segment respiratory edges, preserving unseen gaps as invalid. Includes common belts/oxygen twice, once per sensor view.')


if __name__=='__main__':print(json.dumps(audit_masks(),indent=2))

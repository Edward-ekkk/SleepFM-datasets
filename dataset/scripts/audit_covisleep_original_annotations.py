"""Independently rehash available original EDF members and parse their TAL streams.

This is a source inventory audit, never a physiological/QC or model admission.
Missing original members remain explicitly incomplete. No source files are modified.
"""
from pathlib import Path
import argparse, hashlib, json, math, mmap, re, zlib

def sha_bytes(b): return hashlib.sha256(b).hexdigest()

def audit(path, row):
    expected=row['header'];info=row['zip'];h=hashlib.sha256();crc=0;size=0
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):
            h.update(b);crc=zlib.crc32(b,crc);size+=len(b)
    assert size==info['uncompressed_bytes'] and crc==info['CRC32'], 'SOURCE_MEMBER_CRC_OR_SIZE_MISMATCH'
    with path.open('rb') as f:
        fixed=f.read(256);assert len(fixed)==256 and fixed[:8].strip()==b'0'
        n=int(fixed[252:256]);header_size=int(fixed[184:192]);count=int(fixed[236:244]);step=float(fixed[244:252])
        assert header_size==256+256*n and count>0 and math.isfinite(step) and step>0
        header=fixed+f.read(header_size-256);assert sha_bytes(header)==expected['header_sha256']
        labels=[header[256+16*i:256+16*(i+1)].decode('latin1').strip() for i in range(n)]
        samples_start=256+216*n
        samples=[int(header[samples_start+8*i:samples_start+8*(i+1)]) for i in range(n)]
        assert samples==expected['samples_per_data_record'] and count==expected['data_record_count'] and step==expected['data_record_seconds']
        width=2*sum(samples);assert header_size+count*width==size
        ai=[i for i,label in enumerate(labels) if label=='EDF Annotations'];assert ai
        tal_count=0;text_count=0;durations=0;max_clock_error=0.0;first_clock={}
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
            for i in ai:
                offset=2*sum(samples[:i]);length=2*samples[i]
                for j in range(count):
                    start=header_size+j*width+offset;raw=mm[start:start+length]
                    for tal in raw.split(b'\0'):
                        if not tal:continue
                        parts=tal.split(b'\x14');assert len(parts)>=2 and parts[-1]==b'', 'MALFORMED_TAL_TERMINATOR'
                        clock=parts[0].split(b'\x15');assert len(clock)<=2
                        assert re.fullmatch(rb'[+-](?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)',clock[0]), 'MALFORMED_TAL_ONSET'
                        onset=float(clock[0]);assert math.isfinite(onset)
                        if len(clock)==2:
                            duration=float(clock[1]);assert math.isfinite(duration) and duration>=0;durations+=1
                        texts=[s.decode('utf-8') for s in parts[1:-1] if s]
                        text_count+=len(texts);tal_count+=1
                        if not texts:
                            if i not in first_clock:first_clock[i]=onset-j*step
                            max_clock_error=max(max_clock_error,abs(onset-(first_clock[i]+j*step)))
    return dict(member=row['member'],status='INDEPENDENT_ORIGINAL_TAL_AUDIT_COMPLETE_NOT_ADMITTED',
        full_member_bytes=size,full_member_sha256=h.hexdigest(),CRC32=crc,complete_member_crc_verified=True,
        header_sha256=sha_bytes(header),annotation_channels=len(ai),data_records=count,
        TAL_entries=tal_count,nonempty_annotation_texts=text_count,TAL_with_duration=durations,
        max_timekeeping_clock_error_seconds=max_clock_error,full_signal_QC_performed=False,admitted_event_records=0)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True)
    p.add_argument('--original-dir',type=Path);p.add_argument('--single-member');p.add_argument('--single-file',type=Path)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert bool(a.original_dir)!=bool(a.single_file);assert bool(a.single_file)==bool(a.single_member)
    cfg=json.loads(a.input.read_text(encoding='utf-8'));assert len(cfg['records'])==37
    selected=cfg['records'] if not a.single_member else [r for r in cfg['records'] if r['member']==a.single_member]
    assert selected;records=[];missing=[]
    for row in selected:
        target=a.single_file if a.single_file else a.original_dir/(Path(row['member']).stem+'.edf')
        if not target.exists():missing.append(row['member']);continue
        records.append(audit(target,row))
    result=dict(status='AVAILABLE_ORIGINALS_AUDITED_NOT_ADMITTED',selected=len(selected),audited=len(records),
        missing_members=missing,records=records,script_sha256=sha_bytes(Path(__file__).read_bytes()),
        input_sha256=sha_bytes(a.input.read_bytes()),whole_37_member_coverage=len(records)==37,
        full_archive_MD5_verified=False,full_signal_QC_performed=False,admitted_event_records=0)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['status','selected','audited','missing_members','whole_37_member_coverage']}))

if __name__=='__main__':main()

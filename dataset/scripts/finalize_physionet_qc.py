"""Add full respiratory missing-span masks and explicit audit qualifications."""
import collections, json, pathlib
import numpy as np
import pyedflib
from qc_physionet_sleep import ROOT, dump, write_rows, privacy_review

def spans(mask,fs=1):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False].astype(np.int8)))
    return [{'onset_seconds':int(a)/fs,'duration_seconds':int(b-a)/fs} for a,b in edges.reshape(-1,2)]

p=ROOT/'catalog/records_UCDDB.jsonl'
rows=[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines()]
for r in rows:
    if not r['full_signal_decoded']:continue
    f=pyedflib.EdfReader(r['signal_path'])
    x=np.stack([f.readSignal(r['four_channel_mapping'][k]) for k in ['Flow','SpO2','Thor','Abdo']]);f.close()
    fs=8; n=x.shape[1];same=np.all(x[:,1:]==x[:,:-1],axis=0)
    cuts=np.flatnonzero(~same)+1;starts=np.r_[0,cuts];ends=np.r_[cuts,n]
    missing=np.zeros(n,dtype=bool);synchronous=[]
    for a,b in zip(starts,ends):
        if b-a>=10*fs:
            synchronous.append({'onset_seconds':int(a)/fs,'duration_seconds':int(b-a)/fs,
                                 'spo2_is_zero':bool(np.all(x[1,a:b]==0))})
            missing[a:b]=True
    invalid=np.any(~np.isfinite(x),axis=0)|(x[1]<=0)|(x[1]>100)|missing
    full=n//fs;valid1=~invalid[:full*fs].reshape(full,fs).any(axis=1)
    labels=np.loadtxt(ROOT/'raw/UCDDB'/f"{r['record_id']}_stage.txt",dtype=int)
    r['sleep_label_uncovered_tail_seconds']=r['duration_seconds']-len(labels)*30
    r['sleep_label_tail_policy']='Preserve final 1–30 seconds as unknown; do not extend final stage.'
    r['undocumented_stage_codes_policy']='Code8 occurs in ucddb008/024 and is kept unknown (-1), not guessed as a sleep stage.'
    r['undocumented_stage_epoch_count']=int(sum(int(v) not in range(8) for v in labels))
    r['simultaneous_four_channel_constant_ge10s']=synchronous
    r['proposed_signal_invalid_seconds']=int((~valid1).sum())
    r['proposed_signal_valid_seconds']=int(valid1.sum())
    r['signal_mask_method']='Per-second invalid if any source sample is nonfinite, SpO2<=0 or >100, or within >=10s exact simultaneous four-channel constant run. No removal for isolated respiratory apnea/SpO2 plateau.'
    r['signal_invalid_intervals_seconds']=spans(~valid1)
    r['raw_pair_readable_with_unknown_label_mask']=bool(r['file_sha256_matches_official'] and not r['events_unparsed'] and r['current_four_channel_signal_compatible'])
    r['sleep_origin_requires_confirmation']='Stage file has no timestamps; start-at-PSG convention is explicit provisional mapping. Do not claim independent subepoch synchronization validation.'
    out=ROOT/'qc/UCDDB_masks'/f"{r['record_id']}.npz";out.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(out,signal_valid_1s=valid1)
    r['signal_qc_mask_path']=str(out)
write_rows(p,rows)
s=json.loads((ROOT/'qc/UCDDB_summary.json').read_text(encoding='utf-8'))
s.update(raw_pair_readable_with_unknown_label_mask_records=sum(r.get('raw_pair_readable_with_unknown_label_mask',False) for r in rows),
         undocumented_stage_code8_records=[r['record_id'] for r in rows if r.get('undocumented_stage_epoch_count')],
         undocumented_stage_code8_epochs=sum(r.get('undocumented_stage_epoch_count',0) for r in rows),
         incomplete_sleep_label_tail_seconds_range=[min(r['sleep_label_uncovered_tail_seconds'] for r in rows),max(r['sleep_label_uncovered_tail_seconds'] for r in rows)],
         synchronous_four_channel_constant_records={r['record_id']:r['simultaneous_four_channel_constant_ge10s'] for r in rows if r['simultaneous_four_channel_constant_ge10s']},
         proposed_signal_invalid_seconds=sum(r['proposed_signal_invalid_seconds'] for r in rows),
         proposed_signal_valid_seconds=sum(r['proposed_signal_valid_seconds'] for r in rows),
         stage_epoch_count=sum(sum(r['native_stage_counts'].values()) for r in rows),
         label_origin_caveat='The text hypnograms have no explicit timestamps; alignment at PSG start remains a documented source convention assumption. Final1–30s kept unknown.',
         quality_masks_saved=True,quality_masks_are_proposed_not_existing_frozen_pipeline_outputs=True)
dump(ROOT/'qc/UCDDB_summary.json',s)

p=ROOT/'qc/MITBIH_PSG_summary.json';s=json.loads(p.read_text(encoding='utf-8'))
s.update(missing_auxiliary_document=['slpdb.shtml'],waveform_or_label_sha256_failures=[],
         legacy_header_checksum_mismatch_records=['slp02b'],
         checksum_mismatch_evidence='MITBIH_PSG_slp02b_checksum_crosscheck.json: independent full format212 decoding equals WFDB, official SHA256 passes; source header fields are inconsistent.',
         source_file_integrity_note='The checksum manifest references an unavailable auxiliary HTML page; all waveform/header/label files used here match official SHA256.',
         sleep_annotation_epoch_count=10197)
dump(p,s)
privacy_review()
print(json.dumps({'UCD_records':len(rows),'UCD_invalid_seconds':sum(r['proposed_signal_invalid_seconds'] for r in rows),'code8_epochs':s.get('undocumented_stage_code8_epochs','see UCD summary')},ensure_ascii=False))

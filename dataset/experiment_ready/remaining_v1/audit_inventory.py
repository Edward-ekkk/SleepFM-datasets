"""Re-audit every remaining downloaded source, including unusable modalities.

Private paths/headers stay local. No downloaded program or pickle is executed.
"""
from pathlib import Path
import collections,concurrent.futures,hashlib,io,json,sys,zipfile
import numpy as np
from scipy.io import loadmat
import argparse
_args=argparse.ArgumentParser(description=__doc__)
_args.add_argument('--acquisition-root',type=Path,required=True)
_opts=_args.parse_args()
B=_opts.acquisition_root.resolve();W=B.parents[1];D=Path(__file__).resolve().parents[2];E=Path(__file__).resolve().parent;P=B/'qc/remaining_v1'
DATASETS=['OSASUD','neonatal_robin','pediatric_psg9','RICHSLEEP','APNEA_ECG','MITBIH_PSG','APNIWAVE','hugcdn2014_oxi','github_wearable_ppg_sleep_2p','github_megawiz_hst_15']
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def dump_rows(p,r):p.write_text(''.join(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n' for x in r),encoding='utf-8',newline='\n')
def numeric_digest(arrays):
    h=hashlib.sha256()
    for a in arrays:
        a=np.asarray(a,dtype='<f8').reshape(-1);h.update(np.asarray([len(a)],dtype='<i8').tobytes());h.update(a.tobytes())
    return h.hexdigest()


def main():
    P.mkdir(exist_ok=True)
    catalog_paths={ds:(B if ds.startswith('github_') else D)/'catalog'/('records_'+ds+'.jsonl') for ds in DATASETS}
    catalog={ds:rows(p) for ds,p in catalog_paths.items()}
    receipts={}
    for p in (B/'catalog').glob('download_receipts_*.jsonl'):
        for r in rows(p):
            if r.get('dataset_id') not in DATASETS or not r.get('download_complete') or not r.get('sha256'):continue
            q=Path(r['local_path']);q=q if q.is_absolute() else W/q
            if not q.exists():q=B/'raw'/r['dataset_id']/r['file_name']
            assert q.is_file() and q.resolve().is_relative_to(B.resolve())
            key=str(q.resolve());value=(r['dataset_id'],q,r['sha256'])
            if key in receipts:assert receipts[key][2]==r['sha256']
            receipts[key]=value
    def check(item):
        ds,p,expected=item;actual=sha(p);assert actual==expected,p.name
        return {'dataset_id':ds,'local_path':str(p),'sha256':actual,'bytes':p.stat().st_size,'matches_frozen_download_receipt':True}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:checked=list(pool.map(check,receipts.values()))
    assert set(r['dataset_id'] for r in checked)==set(DATASETS)
    dump_rows(P/'download_integrity.local.jsonl',checked)
    audit={ds:{} for ds in DATASETS};print('SOURCE_FILES',len(checked),flush=True)
    # Fresh complete decoding for all WFDB source records and native annotations.
    sys.path.append(str(B/'scripts/wfdb_env/Lib/site-packages'));import wfdb
    for ds in ['MITBIH_PSG','APNEA_ECG']:
        for r in catalog[ds]:
            rid=r['record_id'];path=B/'raw'/ds/rid;h=wfdb.rdheader(str(path));rec=wfdb.rdrecord(str(path),physical=False,return_res=16);x=rec.d_signal
            expected=r['digital_signal_sha256'] if ds=='APNEA_ECG' else r['physical_signal_identity_sha256']
            assert hashlib.sha256(np.asarray(x,dtype='<i2').tobytes()).hexdigest()==expected
            assert x.shape==(h.sig_len,h.n_sig)
            checks=[(int(x[:,k].sum(dtype=np.int64))&65535)==(int(h.checksum[k])&65535) for k in range(h.n_sig)]
            expected_checks=[c['header_checksum_matches' if ds=='APNEA_ECG' else 'checksum_matches'] for c in r['channels']]
            assert checks==expected_checks,'NEW_WFDB_CHECKSUM_DISAGREEMENT'
            if not all(checks):
                assert ds=='MITBIH_PSG' and rid=='slp02b'
                assert [int(x[:,k].sum(dtype=np.int64))&65535 for k in range(h.n_sig)]==[c['computed_checksum'] for c in r['channels']]
            ann=wfdb.rdann(str(path),'apn' if ds=='APNEA_ECG' else 'st')
            if ds=='APNEA_ECG':
                assert len(ann.sample)==r['minute_label_count'] and Counter(ann.symbol)==Counter(r['label_minutes_by_class'])
                assert np.all(np.diff(ann.sample)==60*h.fs) and np.isin(ann.symbol,['N','A']).all()
            else:
                available={'Flow':any('nasal' in n for n in h.sig_name),'SpO2':'SO2' in h.sig_name,'Thor':any('chest' in n for n in h.sig_name),'Abdo':any('abdom' in n for n in h.sig_name)}
                assert available==r['four_channel_availability'] and not all(available.values())
            audit[ds][rid]={'fresh_full_native_signal_decode':True,'fresh_native_annotation_decode':True,'all_WFDB_checksums_passed':all(checks),
              'native_auxiliary_blocker':None if all(checks) else 'source_slp02b_header_checksum_mismatch_reproduced; native_reader_default_HOLD',
              'signal_sha256_matches_prior_complete_decode':True,'native_annotation_rows':len(ann.sample),'channel_labels':h.sig_name,
              'source_container_sha256':sha(path.with_suffix('.dat'))}
        print('WFDB',ds,len(catalog[ds]),flush=True)
    c05=wfdb.rdrecord(str(B/'raw/APNEA_ECG/c05'),physical=False,return_res=16).d_signal
    c06=wfdb.rdrecord(str(B/'raw/APNEA_ECG/c06'),physical=False,return_res=16).d_signal
    length=min(len(c05),len(c06)-8000);assert np.array_equal(c05[:length],c06[8000:8000+length])
    for rid in ['c05','c06']:audit['APNEA_ECG'][rid]['fresh_exact80s_shift_duplicate_confirmed']=True
    # Every radar segment and duplicate alias is checked, never mapped to PSG leads.
    p=B/'raw/APNIWAVE';x=np.loadtxt(p/'Multiple Distances Three Events.csv',delimiter=',',skiprows=1).reshape(1011,170,5)
    y=np.loadtxt(p/'Labels Three Events.csv',delimiter=',',skiprows=1,dtype=np.int16);groups=collections.defaultdict(list)
    for i,r in enumerate(catalog['APNIWAVE']):
        digest=hashlib.sha256(np.asarray(x[i],dtype='<f8').tobytes()).hexdigest();assert digest==r['decoded_signal_sha256'] and int(y[i])==r['label_code']
        groups[digest].append(r['record_id']);audit['APNIWAVE'][r['record_id']]={'fresh_full_numeric_decode':True,'signal_and_label_match':True,'decoded_signal_sha256':digest}
    for group in groups.values():
        if len(group)>1:
            assert len({int(y[int(r.split('_')[1])]) for r in group})==1
            for rid in group:audit['APNIWAVE'][rid].update(canonical_record_id=group[0],duplicate_alias=rid!=group[0])
    assert len(groups)==1009;print('APNIWAVE',len(catalog['APNIWAVE']),flush=True)
    # Fresh all249 MAT decodes and all published rolling-window identity checks.
    with zipfile.ZipFile(B/'raw/hugcdn2014_oxi/HuGCDN2014-OXI.zip') as z:
        assert z.testzip() is None
        for r in catalog['hugcdn2014_oxi']:
            rid=r['record_id'];m={f:loadmat(io.BytesIO(z.read(f+'/'+rid+'.mat')),simplify_cells=True) for f in ['LABELS','RR','SAT']}
            rr,sat=m['RR']['RR_notch_abs_pr_ada'],m['SAT']['SAT'];l30=np.asarray(m['LABELS']['salida_man']).ravel();l60=np.asarray(m['LABELS']['salida_man_1m']).ravel()
            assert numeric_digest([*rr,*sat])==r['signal_sha256'] and numeric_digest([l30,l60])==r['label_sha256']
            occupied=[i for i,v in enumerate(sat) if np.asarray(v).size];pairs=[i for i in occupied if i+1 in set(occupied)]
            overlap=sum(np.array_equal(sat[i][3000:],sat[i+1][:-3000],equal_nan=True) for i in pairs)
            assert overlap==r['adjacent_240s_overlap_exact_matches'] and len(pairs)==r['adjacent_cell_overlap_checked']
            audit['hugcdn2014_oxi'][rid]={'fresh_all3_MAT_decoded':True,'source_signal_and_labels_match':True,'nonempty_cells':len(occupied),
              'four_minute_adjacent_overlap_pairs':overlap,'minute_label_alignment':'HOLD_no_exporter_mapping; no truncation'}
    print('HuGCDN',len(catalog['hugcdn2014_oxi']),flush=True)
    # For the new model candidates, all required native channel values were freshly
    # decoded by build_sources; bind this artifact rather than claim another decode.
    candidate={(r['dataset_id'],r['record_id']):r for r in rows(E/'source_records.jsonl')};assert len(candidate)==90
    ledger=[]
    reasons={
      'MITBIH_PSG':['no_record_has_all_required_four_channels','respiratory_codes_only30s_epochs'],
      'APNIWAVE':['radar_range_bins_are_not_PSG_channels','no_independent_subject_mapping'],
      'hugcdn2014_oxi':['missing_Flow_Thor_Abdo','minute_labels_to_rolling5min_cells_unproven'],
      'github_wearable_ppg_sleep_2p':['missing_Flow_Thor_Abdo','hardware_PPG_PSG_sync_unproven','data_license_scope_unresolved'],
      'github_megawiz_hst_15':['missing_abdominal_channel','scorer_and_license_provenance_unresolved']}
    for ds in DATASETS:
        for r in catalog[ds]:
            rid=r.get('record_id') or 'patient_'+r['patient'];c=candidate.get((ds,rid))
            evidence=audit[ds].get(rid,{})
            if ds.startswith('github_'):
                evidence={'all_downloaded_source_bytes_freshly_hashed':True,'prior_complete_QC_rebound_by_identical_source_bytes':True,
                    'source_QC_redecoded_in_this_batch':False,'local_private_catalog_sha256':sha(catalog_paths[ds])}
            if c:evidence.update(four_required_native_channels_freshly_redecoded=True,source_candidate_digest=hashlib.sha256(json.dumps(c,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest())
            hold=[] if c else reasons.get(ds,['primary_ECG_record_has_no_four_lead_respiratory_companion'])
            public_catalog='qc/github_sleep_combined_summary.json' if ds.startswith('github_') else 'catalog/records_'+ds+'.jsonl'
            ledger.append({'dataset_id':ds,'record_id':rid,'source_record_catalog':public_catalog,
              'source_record_catalog_sha256':sha(D/public_catalog),
              'four_channel_candidate':c is not None,'current_inference_ready':False,'current_event_ready':False,
              'review_state':'ADMISSION_PENDING' if c else 'CURRENT_FOUR_CHANNEL_HOLD','hold_reasons':hold,
              'label_hold_reasons':c.get('label_hold_reasons',[]) if c else hold,'evidence':evidence,
              'native_auxiliary_scope':{'MITBIH_PSG':'native-channel staging or30s epoch labels only; alternative model required',
                 'APNEA_ECG':'100Hz ECG/minute presence labels; keep source challenge split and conservative groups',
                 'APNIWAVE':'17Hz five radar bins/three-class10s segments; exact aliases excluded; no cross-person claim',
                 'hugcdn2014_oxi':'RR and oxygen signal-only cells; overlapping cells stay together; no supervised minute pairing',
                 'github_wearable_ppg_sleep_2p':'HOLD','github_megawiz_hst_15':'HOLD'}.get(ds,'see_current_candidate')})
    assert len(ledger)==1283 and len({(r['dataset_id'],r['record_id']) for r in ledger})==1283
    dump_rows(E/'inventory_source_records.jsonl',ledger)
    dump(E/'evidence/all_remaining_inventory.json',{'status':'SOURCE_REVIEW_COMPLETE_ADMISSION_PENDING','datasets':10,'records_or_segments':1283,
      'source_counts':{ds:len(catalog[ds]) for ds in DATASETS},'four_channel_candidates':90,'records_rejected_before_four_channel_adaptation':1193,
      'downloaded_files_freshly_hashed':len(checked),'downloaded_bytes_freshly_hashed':sum(r['bytes'] for r in checked),
      'fresh_source_hash_counts_by_dataset':dict(Counter(r['dataset_id'] for r in checked)),
      'private_source_integrity_ledger_sha256':sha(P/'download_integrity.local.jsonl'),'private_paths_or_identity_headers_published':False,
      'fresh_full_WFDB_signal_and_annotation_decodes':88,'fresh_radar_segments_decoded':1011,'unique_radar_segments':1009,'fresh_HuGCDN_MAT_files_decoded':249,
      'GitHub_sources_scope':'Every downloaded file hash rechecked; prior full decode/channel/annotation/embedded-container findings rebound. No new unlicensed publication.',
      'known_duplicates_preserved':['APNIWAVE0153=0327;0366=0606','ApneaECG c05/c06 share an80s-shifted ECG source','MIT slp01a/b andslp02a/b stay in one person group','HST8 MMRX/external EDF containers are alternate representations'],
      'four_channel_candidate_source_records_sha256':sha(E/'source_records.jsonl'),'inventory_source_records_sha256':sha(E/'inventory_source_records.jsonl'),
      'source_code_or_pickle_executed':False,'training_started':False})
    print('ALL_REMAINING_INVENTORY_PASS',len(ledger),flush=True)


Counter=collections.Counter
if __name__=='__main__':main()

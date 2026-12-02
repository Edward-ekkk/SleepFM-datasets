"""Decode all HuGCDN MAT cells; never silently align labels by truncation."""
import collections,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat

ROOT=Path(__file__).resolve().parents[1]
SOURCE='https://data.mendeley.com/datasets/cdxs63gdzc/1'

def numeric_digest(arrays):
    h=hashlib.sha256()
    for a in arrays:
        a=np.asarray(a,dtype='<f8').reshape(-1)
        h.update(np.asarray([len(a)],dtype='<i8').tobytes());h.update(a.tobytes())
    return h.hexdigest()

def main():
    zpath=ROOT/'raw/hugcdn2014_oxi/HuGCDN2014-OXI.zip'
    rows=[];audit=[]
    with zipfile.ZipFile(zpath) as z:
        assert z.testzip() is None
        names=z.namelist();ids=sorted(Path(n).stem for n in names if n.startswith('LABELS/') and n.endswith('.mat'))
        for rid in ids:
            values={}
            for folder in ['LABELS','RR','SAT']:
                name=folder+'/'+rid+'.mat';raw=z.read(name)
                mat=loadmat(io.BytesIO(raw),simplify_cells=True)
                values[folder]={k:v for k,v in mat.items() if not k.startswith('__')}
                audit.append({'member':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'variables':list(values[folder]),'full_mat_decoded':True})
            assert set(values['LABELS'])=={'salida_man','salida_man_1m'}
            assert set(values['RR'])=={'RR_notch_abs_pr_ada'} and set(values['SAT'])=={'SAT'}
            rr=values['RR']['RR_notch_abs_pr_ada'];sat=values['SAT']['SAT'];l30=np.asarray(values['LABELS']['salida_man']).reshape(-1);l60=np.asarray(values['LABELS']['salida_man_1m']).reshape(-1)
            assert len(rr)==len(sat)
            assert set(np.unique(l30))<={0,1} and set(np.unique(l60))<={0,1}
            assert all(np.asarray(a).dtype.kind in 'iuf' for a in [*rr,*sat])
            occupied=[i for i,a in enumerate(sat) if np.asarray(a).size]
            rr_occupied=[i for i,a in enumerate(rr) if np.asarray(a).size]
            rrall=np.concatenate([np.asarray(rr[i]).reshape(-1) for i in rr_occupied])
            satall=np.concatenate([np.asarray(sat[i]).reshape(-1) for i in occupied])
            overlap_pairs=[i for i in occupied if i+1 in set(occupied)]
            overlap_matches=sum(np.array_equal(sat[i][3000:],sat[i+1][:-3000],equal_nan=True) for i in overlap_pairs)
            same_index_cells=occupied==rr_occupied
            array_lengths=collections.Counter(len(np.asarray(sat[i]).reshape(-1)) for i in occupied)
            reduction=np.array_equal(l30[:len(l60)*2].reshape(-1,2).max(axis=1),l60) if len(l30)>=len(l60)*2 else False
            row={'dataset_id':'hugcdn2014_oxi','record_id':rid,'person_group_id':'hugcdn2014_oxi:'+rid,'source_url':SOURCE,'license':'CC-BY-4.0','mat_files_fully_decoded':3,
                 'source_group_code':''.join(c for c in rid if not c.isdigit()),'cell_slots':len(sat),'nonempty_signal_cells':len(occupied),'rr_spo2_nonempty_indices_match':same_index_cells,
                 'nonempty_cell_index_zero_based':occupied,'spo2_cell_sample_lengths':dict(array_lengths),'spo2_source_sampling_hz':50,'observed_cell_duration_seconds':300 if set(array_lengths)=={15000} else None,
                 'adjacent_cell_overlap_checked':len(overlap_pairs),'adjacent_240s_overlap_exact_matches':int(overlap_matches),'adjacent_stride_samples':3000,
                 'RR_is_derived_interbeat_intervals_not_raw_ECG':True,'RR_interval_values':len(rrall),'RR_nonfinite_values':int((~np.isfinite(rrall)).sum()),'RR_nonpositive_values':int((rrall<=0).sum()),
                 'SpO2_nonfinite_values':int((~np.isfinite(satall)).sum()),'SpO2_outside_0_100_values':int(((satall<=0)|(satall>100)).sum()),
                 'label30_count':len(l30),'label60_count':len(l60),'label60_minus_signal_cell_slots':len(l60)-len(sat),'label60_counts':{str(k):int(v) for k,v in zip(*np.unique(l60,return_counts=True))},'label60_equals_any_paired_label30':bool(reduction),
                 'signal_sha256':numeric_digest([*rr,*sat]),'label_sha256':numeric_digest([l30,l60]),'experiment_ready':False,
                 'signal_pretraining_candidate':same_index_cells and np.isfinite(rrall).all().item() and np.isfinite(satall).all().item(),
                 'hold_reasons':['No exported window-start timestamps or exporter mapping proves which minute label supervises each 5-minute cell; retain all original indices/labels, no silent truncation','No Flow/Thor/Abdo or sleep-stage/TST truth for current joint task'],
                 'split_rule':'Group all overlapping cells by source person; random window splits leak 240 seconds of shared signal.'}
            rows.append(row)
    (ROOT/'catalog/records_hugcdn2014_oxi.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    (ROOT/'qc/hugcdn2014_oxi_members.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in audit),encoding='utf-8')
    groups=collections.defaultdict(list)
    for r in rows:groups[r['signal_sha256']].append(r['record_id'])
    summary={'dataset_id':'hugcdn2014_oxi','source_url':SOURCE,'paper_url':'https://doi.org/10.3390/s23094267','license':'CC-BY-4.0','records':len(rows),'mat_files_fully_decoded':len(audit),'archive_crc_all_passed':True,
             'group_counts':dict(collections.Counter(r['source_group_code'] for r in rows)),'whole_record_signal_duplicate_groups':[v for v in groups.values() if len(v)>1],
             'nonempty_five_minute_cells':sum(r['nonempty_signal_cells'] for r in rows),'label60_minus_cell_slots_counts':dict(collections.Counter(r['label60_minus_signal_cell_slots'] for r in rows)),
             'larger_label_length_mismatch_records':[r['record_id'] for r in rows if abs(r['label60_minus_signal_cell_slots'])>1],
             'minute_label_or_reduction_fail_records':[r['record_id'] for r in rows if not r['label60_equals_any_paired_label30']],
             'RR_SpO2_cell_index_mismatches':[r['record_id'] for r in rows if not r['rr_spo2_nonempty_indices_match']],
             'adjacent_240s_overlap_checked':sum(r['adjacent_cell_overlap_checked'] for r in rows),'adjacent_240s_overlap_exact_matches':sum(r['adjacent_240s_overlap_exact_matches'] for r in rows),
             'supervised_ready_records':0,'signal_pretraining_candidates':sum(r['signal_pretraining_candidate'] for r in rows),'raw_ECG_supplied':False,
             'decision':'Full numeric payload verified; 5-minute rolling RR/SpO2 cells are auxiliary signal data. Minute-label alignment remains explicit HOLD; no forced equal-length slicing.'}
    (ROOT/'qc/hugcdn2014_oxi_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(summary,ensure_ascii=False))

if __name__=='__main__':main()

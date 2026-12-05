"""Aggregate only same-night references, retain missing outputs, publish no private rows."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np

from insomnia_reference import build as insomnia
from ipa_reference import build as ipa
from pediatric_reference import build as pediatric

HERE=Path(__file__).resolve().parent
ACQ=HERE.parents[1]/'dataset_acquisition_20261129'
PRED=HERE/'private_predictions'


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def grade(ahi):
    assert math.isfinite(ahi) and ahi>=0
    return int(np.searchsorted([5,15,30],ahi,side='right'))


def predictions(dataset):
    prefix=dataset+'_'
    return {p.stem[len(prefix):]:json.loads(p.read_bytes()) for p in PRED.glob(prefix+'*.json')}


def metric(preds,targets,ids=None):
    keys=list(targets) if ids is None else list(ids)
    assert set(keys)<=set(targets)&set(preds) and len(keys)==len(set(keys))
    cm=np.zeros((4,4),int)
    failures=Counter()
    groups=Counter(targets[k] for k in keys)
    cov=[]
    for k in keys:
        pt=preds[k]
        if pt['status']=='SUCCESS':
            cm[targets[k],pt['original_grade']]+=1
            cov.append(float(pt['coverage_fraction']))
        else:
            failures['+'.join(pt['failure_reasons'])]+=1
    ok=int(np.trace(cm));total=len(keys);scored=int(cm.sum())
    return dict(eligible_reference_nights=total,scored_nights=scored,correct=ok,
                acc_all_eligible=ok/total if total else None,acc_successful=ok/scored if scored else None,
                failures=dict(failures),reference_grade_counts=[groups.get(i,0) for i in range(4)],
                confusion_rows_ref_columns_prediction=cm.tolist(),
                coverage_fraction_min_median_max=np.quantile(cov,[0,.5,1]).tolist() if cov else None)


def get_official():
    sys.path.insert(0,str(HERE/'private_deps'))
    import xlrd
    d=ACQ/'raw/UCDDB/SubjectDetails.xls'
    book=xlrd.open_workbook(str(d)).sheet_by_index(0)
    header=book.row_values(0)
    ids,ahi=header.index('Study Number'),header.index('PSG AHI')
    uc={book.cell_value(i,ids).lower():grade(book.cell_value(i,ahi)) for i in range(1,book.nrows)}
    assert len(uc)==25 and set(uc)==set(predictions('UCDDB'))
    checksum=(ACQ/'raw/UCDDB/SHA256SUMS.txt').read_text()
    assert sha(d) in checksum
    fp=ACQ/'raw/APNEA_ECG/additional-information.txt'
    lines=fp.read_text().splitlines()
    assert any(line.split()[:8]==['Record','Length','non-apn','apnea','hours','AI','HI','AHI'] for line in lines)
    an={s[0]:grade(float(s[7])) for line in lines for s in [line.split()] if len(s)==12 and s[0] in predictions('APNEA_ECG')}
    assert len(an)==8 and set(an)==set(predictions('APNEA_ECG'))
    op=HERE/'osasud_paper.private.xml';ref={}
    for table in ET.parse(op).findall('.//table-wrap'):
        rows=[[''.join(e.itertext()).strip() for e in row] for row in table.findall('.//tr')]
        if not rows or rows[0][:1]!=['Patient'] or rows[0][-1]!='AHI':
            continue
        for row in rows[1:]:
            r=dict(zip(rows[0],row));index=float(r['AHI'])
            approx=(int(r['# apneas'])+int(r['# hypopneas']))/float(r['Recording (hours)'])
            assert abs(approx-index)<1
            ref['patient_'+r['Patient']]=grade(index)
    assert len(ref)==30 and set(ref)==set(predictions('OSASUD'))
    return {'UCDDB':uc,'APNEA_ECG':an,'OSASUD':ref},{'UCDDB_subject_xls_sha256':sha(d),'Apnea_ECG_source_table_sha256':sha(fp),'OSASUD_original_article_xml_sha256':sha(op)}


def main():
    official,provenance=get_official()
    by={d:metric(predictions(d),t) for d,t in official.items()}
    records={}
    requested=('UCDDB','APNEA_ECG','OSASUD','PSG_IPA','respiration_insomnia','insomnia_pressure','RICHSLEEP','neonatal_robin','pediatric_psg9')
    for d in requested:
        pred=predictions(d)
        records[d]=dict(input_nights=len(pred),model_output_nights=sum(p['status']=='SUCCESS' for p in pred.values()))
    p=predictions('PSG_IPA')
    refs=ipa()
    rt={k:grade(np.median([rr['as_scored'] for rr in rs.values()])) for k,rs in refs.items() if 'Respiration' in k}
    lt={k:grade(rs['clinical_context']['as_scored']) for k,rs in refs.items() if 'Limb' in k}
    by['PSG_IPA_respiratory_panel']=metric(p,rt)
    by['PSG_IPA_limb_original_clinical_context']=metric(p,lt)
    by['PSG_IPA_ten_reference_nights']=metric(p,{**rt,**lt})
    individual=[metric(p,{k:grade(refs[k]['manual:'+str(i)]['as_scored']) for k in rt})['correct'] for i in range(1,13)]
    ipa_policy={'manual_panel':12,'nightly_reference':'median manual-reader AHI, all original unique scored apnea/hypopnea intervals divided by the clinical sleep duration inside lights-off/on.',
                'per_reader_correct_out_of_5':individual,'per_reader_correct_min_max':[min(individual),max(individual)],
                'respiratory_panel_nights_with_reader_grade_disagreement':sum(len({grade(r['as_scored']) for r in refs[k].values()})>1 for k in rt),
                'ten_primary_grades_unchanged_restricting_event_onsets_to_sleep':all(grade(np.median([v['sleep_onset'] for v in rs.values()]))==grade(np.median([v['as_scored'] for v in rs.values()])) for rs in refs.values())}
    # Verify the meaning of the source's positional fields.
    # directly match each subject's stage-derived TST to the independent workbook time instead.
    ins=insomnia()
    differences=[]
    for r in ins.values():
        v=r['book']['AQ'];hh=int(v);mm=round((v-hh)*100)
        assert 0<=mm<60 and not r['stage_disagreements'] and not r['outside'] and r['stage_grid_contiguous']
        differences.append(abs(hh*60+mm-r['tst']/60))
    assert max(differences)<=1.5
    known={k:r['stable_grade'] for k,r in ins.items() if r['stable_grade'] is not None}
    pressure=predictions('insomnia_pressure');therm=predictions('respiration_insomnia')
    common={k for k in known if pressure[k]['status']==therm[k]['status']=='SUCCESS'}
    by['insomnia_pressure_reference_known']=metric(pressure,known)
    by['insomnia_thermal_reference_known']=metric(therm,known)
    by['insomnia_pressure_paired']=metric(pressure,known,common)
    by['insomnia_thermal_paired']=metric(therm,known,common)
    pairs=Counter((pressure[k]['original_grade']==known[k],therm[k]['original_grade']==known[k]) for k in common)
    insomnia_policy={'reference':'Source flow-events and sleep-profile TXT on their own wall clocks. Original apnea/hypopnea episodes only; deduplicate identical interval. Uncertain Movement/A intervals bound TST and sleep events. Admit grade only when both extremes agree.',
                     'whole_night_start_time_alignment_to_waveforms_required':False,
                     'book_TST_as_hours_minutes_max_difference_vs_stage_minutes':max(differences),
                     'reference_ambiguous_nights':len(ins)-len(known),
                     'paired_both_correct':pairs[True,True],'paired_pressure_only_correct':pairs[True,False],
                     'paired_thermal_only_correct':pairs[False,True],'paired_both_wrong':pairs[False,False]}
    ped=pediatric()
    t={k:r['grade'] for k,r in ped.items() if r['status']=='stable_reconstructed_band'}
    by['pediatric_psg9_numeric_bands_only']=metric(predictions('pediatric_psg9'),t)
    out=dict(scope='Eight additional datasets; second Iran flow is a paired view, not a new night. Strict prediction failures remain incorrect for accuracy on eligible reference nights.',
             input_and_output=records,metrics=by,reference_sources=provenance,ipa_reference=ipa_policy,insomnia_reference=insomnia_policy,
             non_pooled_reasons={
                 'OSASUD':'Published Table 1 reports index based on recording hours. Supplementary agreement with recording-time reference.',
                 'APNEA_ECG':'Published AHI from the eight respiratory companion records. No mild or moderate references. Full training wave comparison unverified.',
                 'neonatal_robin':'No reference TST or validated night-level AHI. The analysis-start/stop and movement markers do not define sleep.',
                 'RICHSLEEP':'Source supplies hypnograms; no night-level apnea count or official AHI. Healthy recruitment does not establish a reference grade.',
                 'pediatric_psg9':'Only fixed numeric bins 5/15/30; no interpretation as pediatric severity. Eight complete same-night XDF records; one second EDF session missing.',
                 'PSG_IPA':'Five respiratory panel nights cleared actual training waveform comparison. Five clinical-context comparison nights kept separate. Sleep-stage/arousal tasks (10) do not contain respiratory event references.',
                 'respiration_insomnia':'Whole-night annotation aggregate only. Window-to-MAT clock anchor not established; do not admit as newly validated window supervision. Training-wave independence not certified.'},
             sources={
                 'UCDDB':'https://physionet.org/content/ucddb/1.0.0/SubjectDetails.xls',
                 'APNEA_ECG':'https://physionet.org/content/apnea-ecg/1.0.0/additional-information.txt',
                 'OSASUD':'https://doi.org/10.1038/s41597-022-01272-y',
                 'PSG_IPA':'https://physionet.org/content/psg-ipa/1.0.0/',
                 'respiration_insomnia':'https://doi.org/10.17632/zt4rgyf5yf.2',
                 'pediatric_psg9':'https://doi.org/10.5281/zenodo.23222498',
                 'neonatal_robin':'https://doi.org/10.5281/zenodo.7711137',
                 'RICHSLEEP':'https://doi.org/10.17632/35dp3db8yj.1'})
    inventory=ACQ/'SleepFM/dataset/experiment_ready/remaining_v1/inventory_records.jsonl'
    counts=Counter(json.loads(line)['dataset_id'] for line in inventory.open())
    absent={'MITBIH_PSG':'No release record contains all four required inputs.',
            'APNIWAVE':'Five radar range bins; 1011 released identifiers include two exact aliases. Units are segments.',
            'hugcdn2014_oxi':'RR / SpO2 only; no independent flow and respiratory effort pair.',
            'github_megawiz_hst_15':'Abdominal belt missing. Some containers duplicate the same capture.',
            'github_wearable_ppg_sleep_2p':'No airflow or thoracic/abdominal belts.'}
    out['additional_inventory_without_four_channels']={d:{'source_items':counts[d],'model_output_nights':0,'evaluable_nights':0,'reason':s} for d,s in absent.items()}
    assert counts['APNEA_ECG']==70 and records['APNEA_ECG']['input_nights']==8
    out['apnea_ecg_scope']='70 ECG items in inventory, 8 with all required respiratory companion signals and 62 with no four-channel companion.'
    (HERE/'results.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    for d,s in by.items():
        print(d,s['correct'],s['eligible_reference_nights'],s['scored_nights'])


if __name__=='__main__':
    main()

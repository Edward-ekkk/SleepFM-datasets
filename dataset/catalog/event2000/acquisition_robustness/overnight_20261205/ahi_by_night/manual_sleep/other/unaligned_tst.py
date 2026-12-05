"""Duration-only sensitivity where nightly PSG sleep is known but its signal clock is unresolved."""
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]
OLD=OUT/'ahi_external_20261205/other'
DATA=OUT/'dataset_acquisition_20261129'
sys.path[:0]=[str(OLD),str(OLD/'private_deps')]
from pediatric_reference import build as pediatric


def grade(x):return int(np.searchsorted([5,15,30],x,side='right'))
def load(p):return json.loads(p.read_bytes())
def pred(ds,rid):return load(OLD/f'private_predictions/{ds}_{rid}.json')


def summary(items):
    counts={'n':len(items),'auto_correct':0,'full_tst_correct':0,'corrected':0,'worsened':0,'full_tst_high_correct':0,'pred_grade_sensitive_to_unknown_sleep':0}
    diffs=[];pc=[];changes=[];source_s=[]
    for previous,tst,tst_high,reference in items:
        assert previous['status']=='SUCCESS' and 0<tst<=tst_high
        n=previous['predicted_cluster_count'];new=n*3600/tst;high=n*3600/tst_high
        g=grade(new);h=grade(high);old=previous['original_grade']
        counts['auto_correct']+=int(old==reference);counts['full_tst_correct']+=int(g==reference);counts['full_tst_high_correct']+=int(h==reference)
        counts['corrected']+=int(old!=reference and g==reference);counts['worsened']+=int(old==reference and g!=reference)
        counts['pred_grade_sensitive_to_unknown_sleep']+=int(h!=g)
        pc.append(previous['coverage_fraction']);diffs.append((previous['predicted_sleep_seconds']-tst)/3600);changes.append(new-previous['predicted_ahi']);source_s.append(tst/3600)
    return dict(**counts,median_full_sleep_hours=float(np.median(source_s)),median_auto_observed_sleep_minus_full_sleep_hours=float(np.median(diffs)),
                median_prediction_change_per_hour=float(np.median(changes)),median_qc_coverage=float(np.median(pc)))


def main():
    import xlrd
    r=DATA/'raw/UCDDB';w=xlrd.open_workbook(str(r/'SubjectDetails.xls')).sheet_by_index(0)
    checks={name.lstrip('*'):h for h,name in [line.split() for line in (r/'SHA256SUMS.txt').read_text().splitlines()]}
    import hashlib
    sites={};arr=[];deltas=[]
    for i in range(1,w.nrows):
        rid=w.cell_value(i,1).lower();fp=r/(rid+'_stage.txt'); assert hashlib.sha256(fp.read_bytes()).hexdigest()==checks[fp.name]
        stages=np.loadtxt(fp,dtype='i2');assert set(stages)<={0,1,2,3,4,5,6,8,9}
        tst=int(np.isin(stages,[1,2,3,4,5]).sum())*30
        deltas.append(abs(tst/60-60*w.cell_value(i,10)*w.cell_value(i,11)/100))
        unknown=int(np.isin(stages,[6,8,9]).sum())*30
        arr.append((pred('UCDDB',rid),tst,tst+unknown,grade(w.cell_value(i,6))))
    sites['UCDDB']=summary(arr)
    sites['UCDDB']['max_abs_sleep_minutes_vs_published_duration_times_efficiency']=max(deltas)
    ins=load(OLD/'insomnia_reference.private.json');paired=[]
    for rid,s in ins.items():
        if s['stable_grade'] is None:continue
        a=pred('insomnia_pressure',rid);b=pred('respiration_insomnia',rid)
        if a['status']==b['status']=='SUCCESS':paired.append((rid,s))
    for f in ['insomnia_pressure','respiration_insomnia']:
        sites['Iran_'+f]=summary([(pred(f,k),s['tst'],s['tst']+s['unknown_s'],s['stable_grade']) for k,s in paired])
    ped=pediatric();sites['Pediatric_PSG9_numeric_only']=summary([(pred('pediatric_psg9',k),s['minimum_sleep_s'],s['minimum_sleep_s']+s['extra_possible_sleep_s'],s['grade']) for k,s in ped.items() if s.get('grade') is not None])
    assert sites['UCDDB']['n']==25 and len(paired)==78 and sites['Pediatric_PSG9_numeric_only']['n']==8
    aligned={}
    for site in ('india','ipa','iran'):
        for cohort,records in load(HERE/(site+'_private.json')).items():
            if cohort.startswith(('Iran_earlier_','Iran_later_')):continue
            assert len({r['record_id'] for r in records})==len(records)
            matched=sum(grade(r['auto_count']*3600/r['full_sleep_s'])==r['reference_grade'] for r in records)
            aligned[cohort]=dict(n=len(records),full_tst_correct=matched)
    result=dict(method='Keep previously predicted, observed-interval event cluster count unchanged and divide by the full native scored sleep hours. This covers different time in numerator and denominator; it diagnoses sensitivity only and is not a matched-domain manual-stage score. full_tst_high_correct includes ambiguous scored stages as sleep.',
                aligned_cohort_full_tst_only=aligned,
                datasets=sites,ineligible={'APSAA':'No PSG sleep reference; adult polygraph recording-time index.','OSASUD':'No independent cumulative PSG sleep; published respiratory index normalizes by recording time.',
                'APNEA_ECG':'Eight four-signal records have official numeric AHI; the physiological minute annotation is apnea occurrence, and an independent sleep hypnogram or total sleep hours are unavailable.',
                'RICHSLEEP':'24 source sleep profiles, no concomitant individual reference AHI or respiratory events.','neonatal_robin':'19 records with event markers, no independent staging or TST.'})
    (HERE/'whole_tst_sensitivity.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(sites))

if __name__=='__main__':main()

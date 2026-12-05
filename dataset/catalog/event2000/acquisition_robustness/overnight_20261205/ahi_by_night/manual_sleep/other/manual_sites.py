"""Real matched-night sleep, event and coverage controls for the previously scored sources."""
from collections import defaultdict
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]
PREV=OUT/'ahi_external_20261205'
DATA=OUT/'dataset_acquisition_20261129'
DS=DATA/'SleepFM/dataset'
sys.path[:0]=[str(HERE.parent),str(PREV/'spain_india'),str(PREV/'other')]
from diagnostics import WindowScores,diagnose_scores,summarize
import prepare_india
from score_registered import MODEL,checked


def load(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(l) for l in p.read_bytes().splitlines() if l.strip()]
def dump(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n',encoding='utf8')
def grade(x):return int(np.searchsorted([5.,15.,30.],x,side='right'))


def exposure(segments,starts):
    """Exact staged seconds in the QC-valid ten second targets using half-open intervals."""
    seg=np.asarray(segments,dtype=float)
    if not len(seg):return np.zeros(len(starts))
    seg=seg[np.argsort(seg[:,0],kind='stable')]
    lo,hi=seg.T
    assert np.all(hi>lo) and np.all(lo[1:]>=hi[:-1]-1e-6)
    prefix=np.r_[0.,np.cumsum(hi-lo)]
    def integrated(t):
        j=np.searchsorted(hi,t,side='right')
        return prefix[j]+np.clip(t-lo[np.minimum(j,len(lo)-1)],0,np.where(j<len(lo),hi[np.minimum(j,len(lo)-1)]-lo[np.minimum(j,len(lo)-1)],0))
    return np.clip(integrated(starts+50)-integrated(starts+40),0,10)


def diagnose(model,x,starts,known,asleep,events,tst,reference,old):
    duration=x.shape[1]//32
    probabilities=model.score(x,starts,duration)
    result=diagnose_scores(starts,*probabilities,duration,exposure(known,starts),exposure(asleep,starts),events,tst,reference)
    assert result['auto_all']==old['predicted_ahi'] and result['auto_sleep_s']==old['predicted_sleep_seconds']
    assert result['auto_count']==old.get('predicted_event_count',old.get('predicted_cluster_count'))
    return result,probabilities


def india(model):
    prior={r['record_id']:r for r in load(PREV/'spain_india/private/india_reference_audit.json')}
    ans=defaultdict(list)
    for rid,native,reg,_,official in prepare_india.roster():
        r=prior[rid]
        source=load(DATA/f'qc/isleeps_details/{rid}_labels.json')
        assert source['record_id']==rid and source['flow_sheet_path'] and source['stage_grid_max_error_seconds']<1e-4
        checked(prepare_india.RAW/(rid+'.xlsx'),native.get('XLSX_sha256') or native['xlsx_sha256'])
        known=[];asleep=[]
        for s in source['stage_rows']:
            pair=(s['onset_seconds'],s['onset_seconds']+s['duration_seconds'])
            if s['stage5']>=0:known.append(pair)
            if s['stage5']>0:asleep.append(pair)
        ev=[e['onset_seconds'] for e in source['event_rows'] if e['event_name'] in {'Hypopnea','Central Hypopnea','Obstructive Hypopnea','Central Apnea','Mixed Apnea','Obstructive Apnea'}
            and e['source_sleep_stage'] in {'N1','N2','N3','N4','REM'}]
        tst=sum(b-a for a,b in asleep)
        assert np.isclose(tst,r['worksheet_tst_seconds']) and len(ev)==r['worksheet_event_count']
        file=DATA/reg['signal_npz_path'];checked(file,reg['signal_npz_sha256'])
        with np.load(file,allow_pickle=False) as orig,np.load(prepare_india.CACHE/(rid+'.npz'),allow_pickle=False) as alt:
            signal=orig['x']
            for sensor in ('thermal','pressure'):
                if sensor=='pressure':signal[0]=alt['pressure']
                starts=alt[sensor+'_starts']
                diag,_=diagnose(model,signal,starts,known,asleep,ev,tst,r['worksheet_ahi'],r[sensor])
                diag['record_id']=rid
                ans['India_worksheet_'+sensor].append(diag)
                if official is not None:ans['India_official_'+sensor].append(dict(diag,reference=official,reference_grade=grade(official)))
    assert [len(ans['India_'+s+'_pressure']) for s in ('official','worksheet')]==[83,88]
    return ans


def registry():
    return {(r['dataset_id'],r['record_id']):r for name in ('','additional_v1','remaining_v1') for r in rows(DS/'experiment_ready'/name/'inference_registry.jsonl')}


def prior(ds,rid):return load(PREV/'other/private_predictions'/(ds+'_'+rid+'.json'))


def registered(reg):
    sig=DS/(reg.get('signal_path') or reg['signal_npz_path']);plan=DS/reg['plan_path']
    checked(sig,reg.get('signal_sha256') or reg['signal_npz_sha256']);checked(plan,reg['plan_sha256'])
    with np.load(sig,allow_pickle=False) as f,np.load(plan,allow_pickle=False) as p:return f['x'],p['input_starts_seconds']


def ipa(model):
    from ipa_reference import POS,SLEEP
    regs=registry();items=defaultdict(list)
    for r in rows(DS/'experiment_ready/additional_v1/evidence/psg_exact_intervals.jsonl'):
        if r['reference']=='clinical_context' or r['reference'].startswith('manual:'):items[r['record_id']].append(r)
    ans=defaultdict(list)
    for rid,sources in items.items():
        x,starts=registered(regs['PSG_IPA',rid]);old=prior('PSG_IPA',rid);duration=x.shape[1]//32
        probs=model.score(x,starts,duration);scoring=[]
        for src in sources:
            spans={(i['label'],i['start_sample32']/32,i['end_sample32']/32) for i in src['rows']}
            off,=[a for l,a,b in spans if l=='Lights off'];on,=[a for l,a,b in spans if l=='Lights on']
            stage=sorted((l,max(a,off),min(b,on)) for l,a,b in spans if l in SLEEP|{'Sleep stage W'} and min(b,on)>max(a,off))
            known=[(a,b) for _,a,b in stage];asleep=[(a,b) for l,a,b in stage if l in SLEEP]
            evp={(a,b) for l,a,b in spans if l.lower() in POS};events=[a for a,b in evp];tst=sum(b-a for a,b in asleep)
            scoring.append(diagnose_scores(starts,*probs,duration,exposure(known,starts),exposure(asleep,starts),events,tst))
        assert len(scoring)==(12 if 'Respiration' in rid else 1)
        assert len({(v['auto_all'],v['manual'],v['manual_sleep_s'],v['known_observed_s'],v['full_sleep_s']) for v in scoring})==1
        d=scoring[0].copy()
        for k in ('source_full','full_events','oracle_observed','events_observed','events_observed_sleep','events_observed_any_qc'):
            d[k]=float(np.median([v[k] for v in scoring])) if scoring[0][k] is not None else None
        d.update(reference=d['source_full'],reference_grade=grade(d['source_full']))
        d['record_id']=rid
        assert d['auto_all']==old['predicted_ahi'] and d['auto_count']==old['predicted_cluster_count']
        ans['IPA_panel' if 'Respiration' in rid else 'IPA_clinical'].append(d)
    return ans


def iran(model):
    from insomnia_reference import SLEEP,EVENTS,AMBIGUOUS,stamp
    targets=load(PREV/'other/insomnia_reference.private.json')
    clock={c['subject_id']:c for c in rows(DATA/'qc/respiration_insomnia/adapter_record_registry.jsonl')}
    src=defaultdict(dict); regs=registry()
    for r in rows(DATA/'qc/respiration_insomnia/decoded_labels.jsonl'):
        if r['kind'] in ('flow_events','stages'):src[r['subject_id']][r['kind']]=r
    ans=defaultdict(list)
    for rid,t in targets.items():
        old={'pressure':prior('insomnia_pressure',rid),'thermal':prior('respiration_insomnia',rid)}
        if t['stable_grade'] is None or clock[rid]['alignment_status']!='accepted' or any(old[m]['status']!='SUCCESS' for m in old):continue
        assert clock[rid]['time_uncertainty_s']<=2 and not t['stage_disagreements']
        shifts=clock[rid]['all_source_clock_to_mat_offsets_s']; rec=src[rid]
        for kind in ('stages','flow_events'):
            delta=(stamp(rec[kind]['start_time'])-stamp(clock[rid]['reference_spo2_start_time'])).total_seconds()
            assert abs(delta)<=120 and shifts[kind]==delta+clock[rid]['txt_time_to_mat_shift_s']
        assert clock[rid]['exact_fraction']>=.98 and min(clock[rid]['quarter_exact_fractions'])>=.95
        known=[];asleep=[]; srows=rec['stages']['rows']
        for s in srows:
            a=s['onset_s']+shifts['stages'];pair=(a,a+30)
            if s['label'] not in AMBIGUOUS:known.append(pair)
            if s['label'] in SLEEP:asleep.append(pair)
        tst=t['tst'];base=srows[0]['onset_s']+shifts['stages']
        assert np.isclose(tst,sum(b-a for a,b in asleep))
        pos=set()
        for e in rec['flow_events']['rows']:
            if e['event_type'] not in EVENTS:continue
            a=e['onset_s']+shifts['flow_events'];aligned=srows[int(np.floor((a-base)/30))]['label'];stage=e.get('event_stage')
            if stage not in SLEEP|{'Wake'}:stage=aligned
            if stage in SLEEP:pos.add((a,e['duration_s']))
        ev=[a for a,b in pos];assert len(ev)==t['sleep'] and grade(len(ev)*3600/tst)==t['stable_grade']
        for sensor in ('thermal','pressure'):
            if sensor=='thermal':x,starts=registered(regs['respiration_insomnia',rid])
            else:
                with np.load(PREV/f'other/private_pressure_inputs/{rid}.npz',allow_pickle=False) as f:x,starts=f['x'],f['starts']
            diag,prob=diagnose(model,x,starts,known,asleep,ev,tst,None,old[sensor])
            diag['record_id']=rid
            ans['Iran_aligned_'+sensor].append(diag)
            for name,sign in [('earlier',-1),('later',1)]:
                off=clock[rid]['time_uncertainty_s']*sign
                ds=diagnose_scores(starts,*prob,x.shape[1]//32,exposure(np.asarray(known)+off,starts),exposure(np.asarray(asleep)+off,starts),np.asarray(ev)+off,tst)
                ds['record_id']=rid
                ans['Iran_'+name+'_'+sensor].append(ds)
    return ans


if __name__=='__main__':
    model=WindowScores(model_root=MODEL)
    for name in (sys.argv[1:] or ['india','ipa','iran']):
        result={'india':india,'ipa':ipa,'iran':iran}[name](model)
        dump(HERE/(name+'_private.json'),result)
        dump(HERE/(name+'_aggregate.json'),{k:summarize(v) for k,v in result.items()})
        print(name,[(k,len(v),sum(d['manual_grade']==d['reference_grade'] for d in v)) for k,v in result.items()],flush=True)

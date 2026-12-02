"""Estimate source-clock -> MAT offsets from matching the same SpO2 signal.
No labels, outcomes, or model performance are used to optimize offsets.
"""
import argparse,collections,datetime,io,json,subprocess
from pathlib import Path
import numpy as np
import scipy.io
from qc_respiration_insomnia import ROOT,RAW,OUT,TAR,ident,names

def fit(raw,rows):
    valid=[]
    for r in rows:
        try:v=float(r['label'])
        except ValueError:continue
        if 50<=v<=100:valid.append((r['onset_s'],v))
    xy=np.asarray(valid);t=xy[:,0];v=xy[:,1]
    shifts=np.arange(-120,120.001,.25)
    def score(sub):
        ti=t[sub];vi=v[sub]
        idx=np.rint(4*(ti[None,:]+shifts[:,None])).astype(np.int64)
        inside=(idx>=0)&(idx<len(raw));av=raw[np.clip(idx,0,len(raw)-1)];good=inside&(av>=50)&(av<=100)
        den=good.sum(axis=1);eq=((av==vi[None,:])&good).sum(axis=1)
        frac=np.divide(eq,den,out=np.zeros(len(shifts)),where=den>0)
        mae=np.divide(np.where(good,np.abs(av-vi[None,:]),0).sum(axis=1),den,out=np.full(len(shifts),100.),where=den>0)
        best=np.flatnonzero(frac==frac.max());best=best[mae[best]==mae[best].min()]
        ix=int(best[len(best)//2]);top=np.flatnonzero(frac>=frac.max()-.001)
        return {'best_shift_s':float(shifts[ix]),'exact_fraction':float(frac[ix]),'mae':float(mae[ix]),'numeric_comparisons':int(den[ix]),
                'tied_best_shifts_s':shifts[best].tolist(),'within_0_001_of_best_shift_min_s':float(shifts[top.min()]),'within_0_001_of_best_shift_max_s':float(shifts[top.max()]),
                'score_at_zero':float(frac[np.flatnonzero(shifts==0)[0]])}
    allscore=score(np.ones(len(t),dtype=bool));quarters=[]
    for lo,hi in [(0,.25),(.25,.5),(.5,.75),(.75,1.001)]:
        subset=(t>=len(raw)/4*lo)&(t<len(raw)/4*hi)
        quarters.append(score(subset) if subset.sum()>=20 else {'error':'too few matched numeric points','points':int(subset.sum())})
    allscore['quarters']=quarters;allscore['numeric_txt_rows']=len(t);allscore['searched_shift_range_s']=[-120,120];allscore['step_s']=.25
    allscore['equation']='MAT elapsed seconds = TXT timestamp seconds since TXT StartTime + best_shift_s'
    return allscore

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--mean30',action='store_true');args=ap.parse_args()
    labels={r['subject_id']:r for r in map(json.loads,(OUT/'decoded_labels.jsonl').read_text(encoding='utf-8').splitlines()) if r['kind']=='spo2_text_export'}
    result=[]
    for member in names(RAW/'SpO2.rar','.mat'):
        b=subprocess.run([TAR,'-xOf',str(RAW/'SpO2.rar'),member],capture_output=True,check=True).stdout
        data=scipy.io.loadmat(io.BytesIO(b),simplify_cells=True)
        for k,group in data.items():
            if k.startswith('__'):continue
            for key,raw in group.items():
                sid=ident(key);r=labels[sid];raw=np.asarray(raw).ravel().astype(float)
                if args.mean30:
                    if r['interval_s']!=30:continue
                    good=(raw>=50)&(raw<=100);cs=np.r_[0,np.cumsum(np.where(good,raw,0))];cn=np.r_[0,np.cumsum(good)];L=120
                    den=cn[L:]-cn[:-L];means=np.full(len(raw),np.nan)
                    means[:len(raw)-L+1]=np.divide(cs[L:]-cs[:-L],den,out=np.full(len(den),np.nan),where=den>=L*.8)
                    raw=np.floor(means+.5)
                sc=fit(raw,r['rows'])
                row={'subject_id':sid,'source_spo2_txt_start_time':r['start_time'],'text_export_interval_s':r['interval_s'],'native_sampling_hz':4,'method':'same-signal exact-value agreement over full record; independent quarter consistency','transformation':'30s forward valid-value mean rounded half-up; >=80% valid samples' if args.mean30 else 'native point value','fit':sc}
                result.append(row)
                print(json.dumps({'id':sid,'shift':sc['best_shift_s'],'exact':round(sc['exact_fraction'],4),'mae':round(sc['mae'],3),'quarters':[x.get('best_shift_s') for x in sc['quarters']]}),flush=True)
    (OUT/('spo2_clock_alignment_mean30.jsonl' if args.mean30 else 'spo2_clock_alignment_diagnostics.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in result),encoding='utf-8')

if __name__=='__main__':main()

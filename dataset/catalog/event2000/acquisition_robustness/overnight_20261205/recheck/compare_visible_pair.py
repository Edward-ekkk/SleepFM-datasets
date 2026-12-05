"""Screen a signal pair for a copied recording using dispersed visible 80-second templates.

Query inputs need at least two qualifying segments after removing the first and last
15 minutes. The shared template matrix is process-local. Use separate processes
for concurrent calls with different query arrays.
"""
import argparse,hashlib,json
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from scipy.fft import rfft,irfft,next_fast_len
from scipy.signal import find_peaks
F=32;L=80;M=L*F;K=40;MAX=6;RADIUS=3;PHASES=tuple(range(0,32,4))


def signal_features(x):
    x=np.asarray(x,dtype=np.float32)
    n=x.shape[1]//32
    means=x[:,:n*32].reshape(4,n,32).mean(axis=2,dtype=np.float64).astype(np.float32)
    thor=x[2,:n*32]
    envelope=np.abs(np.diff(thor,prepend=thor[:1])).reshape(n,32).mean(axis=1,dtype=np.float64).astype(np.float32)
    return means,np.stack([means[1],envelope])

def full(mask,length):
    p=np.r_[0,np.cumsum(~mask,dtype="int64")];return p[length:]==p[:-length]

def prepare():
    for j,q in enumerate(queries):
        x,mask=q
        if mask.ndim==2:mask=mask.all(axis=0)
        _,orig=signal_features(x);thor=orig[1]
        starts=np.arange(900,len(mask)-900-L+1,10)
        starts=starts[full(mask,L+8)[starts-4]]
        assert len(starts)>0
        # Six disjoint, temporally dispersed clinical-context-valid segments. The
        # pre-set groups use acquisition time, then maximize envelope variation.
        qualities={}
        for start in starts:
            block=x[:,start*F:(start+L)*F]
            v=thor[start:start+L].astype("f8").reshape(-1,2).mean(axis=1)
            if np.isfinite(block).all() and np.all(np.std(block[[0,2,3]],axis=1,dtype="f8")>1e-10) and np.std(v)>1e-10:
                qualities[int(start)]=float(np.std(v)/max(np.mean(np.abs(v)),1e-12))
        ranked=sorted(qualities,key=lambda s:(-qualities[s],s))
        chosen=[]
        for group in np.array_split(np.array(sorted(qualities)),MAX):
            for s in sorted(map(int,group),key=lambda s:(-qualities[s],s)):
                if all(abs(s-v)>=160 for v in chosen):chosen.append(s);break
        for s in ranked:
            if len(chosen)==MAX:break
            if all(abs(s-v)>=160 for v in chosen):chosen.append(s)
        assert len(chosen)>=2
        first=len(info)
        for start in sorted(chosen):
            # A coarse baseline envelope already has a fixed 1-second origin.
            # Project the query onto eight alternative subsecond origins so
            # fractional alignment does not wash out respiratory transients.
            t=[]
            for sub in PHASES:
                at=start*F+sub
                dt=np.abs(np.diff(np.asarray(x[2,at-1:at+M],dtype="f8")))
                b=dt.reshape(K,2*F).mean(axis=1);b-=b.mean();b/=np.linalg.norm(b)
                t.append(b)
            t=np.stack(t).astype("f4")
            block=np.array(x[:,start*F:(start+L)*F],dtype="f8")
            contour=block[[0,2,3]].copy();contour-=contour.mean(axis=1,keepdims=True);contour/=np.linalg.norm(contour,axis=1,keepdims=True)
            info.append(dict(query=j,start=start,coarse_sha256=hashlib.sha256(t.astype("<f8").tobytes()).hexdigest(),
                native_sha256=hashlib.sha256(block.astype("<f4").tobytes()).hexdigest()))
            features.append(t);native.append(contour)
        query_ranges.append([first,len(info)])

def all_coarse(thor):
    peaks={}
    for phase in (0,1):
        v=thor[phase:];v=v[:len(v)//2*2].astype("f8").reshape(-1,2).mean(axis=1)
        if len(v)<K:continue
        good=np.isfinite(v);v=np.where(good,v,0.);v-=np.mean(v)
        ps=np.r_[0.,np.cumsum(v)];ps2=np.r_[0.,np.cumsum(v*v)]
        den=np.sqrt(np.maximum(ps2[K:]-ps2[:-K]-(ps[K:]-ps[:-K])**2/K,0))
        allowed=full(good,K)&(den>1e-10)
        if not np.any(allowed):continue
        nfft=next_fast_len(len(v)+K-1)
        if nfft not in fcache:
            if len(fcache)>=2:fcache.pop(next(iter(fcache)))
            fcache[nfft]=rfft(T[:,:,::-1],nfft,axis=2,workers=1)
        spec=rfft(v.astype("f4"),nfft)
        for lo in range(0,len(T),2):
            conv=irfft(fcache[nfft][lo:lo+2]*spec,nfft,axis=2,workers=1)[:,:,K-1:len(v)]
            for off,row in enumerate(np.max(conv,axis=1)):
                corr=np.zeros(len(den));np.divide(row,den,out=corr,where=allowed)
                # Absolute gain/polarity has no effect on thoracic derivative magnitude.
                ix=find_peaks(corr,height=.90)[0].tolist()
                if corr[0]>=.90:ix.append(0)
                if len(corr)>1 and corr[-1]>=.90:ix.append(len(corr)-1)
                for i in ix:
                    t=lo+off;at=2*i+phase;peaks[(t,at)]=max(peaks.get((t,at),0.),float(corr[i]))
    return peaks

def verify(peaks,x):
    weak=defaultdict(list);strong=defaultdict(list);un=Counter()
    for (t,at),coarse in peaks.items():
        q=info[t]["query"];lo=max(0,(at-RADIUS)*F);hi=min(x.shape[1],(at+L+RADIUS)*F)
        if hi-lo<M:un[q]+=1;continue
        z=np.asarray(x[[0,2,3],lo:hi],dtype="f8");curves=[]
        for lead,row in enumerate(z):
            good=np.isfinite(row);b=np.where(good,row,0.)
            b-=b.mean()
            p=np.r_[0.,np.cumsum(b)];p2=np.r_[0.,np.cumsum(b*b)]
            den=np.sqrt(np.maximum(0,p2[M:]-p2[:-M]-(p[M:]-p[:-M])**2/M))
            ok=full(good,M)&(den>1e-10);values=np.full(len(den),np.nan)
            np.divide(np.abs(np.correlate(b,N[t,lead],mode="valid")),den,out=values,where=ok)
            curves.append(values)
        curves=np.stack(curves);comparable=np.isfinite(curves).sum(axis=0)>=2
        if not comparable.any():un[q]+=1;continue
        ranked=np.sort(np.nan_to_num(curves,nan=-1.),axis=0);a=ranked[-1];b=ranked[-2]
        hits=np.flatnonzero(comparable&(a>=.95))
        if len(hits):
            k=hits[np.argmax(a[hits])]
            weak[q].append((t,lo+int(k)-info[t]["start"]*F,float(a[k]),float(b[k])))
        solid=np.flatnonzero(comparable&(b>.995))
        if len(solid):
            k=solid[np.argmax(b[solid])]
            strong[q].append((t,lo+int(k)-info[t]["start"]*F,float(a[k]),float(b[k])))
    return weak,strong,un

def compact(weak,strong,un,peaks):
    out=[]
    for j,q in enumerate(queries):
        ss=strong[j];ww=weak[j]
        repeated=False
        for a in ss:
            if any(a[0]!=b[0] and abs(a[1]-b[1])<=F for b in ss):repeated=True;break
        out.append(dict(coarse=sum(info[t]["query"]==j for t,at in peaks),noncomparable=un[j],single_review=len(ww),two_lead_gt995=len(ss),
                        repeated_consistent_two_lead=bool(repeated),distinct_strong_templates=len({x[0] for x in ss}),
                        max_single=max((x[2] for x in ww),default=None),max_second=max((x[3] for x in ss),default=None),
                        strong_points=sorted({(t,lag) for t,lag,a,b in ss})))
    return out


def compare(query,mask,reference):
    """Compare four-channel 32 Hz arrays ordered airflow, SpO2, thorax, abdomen."""
    global queries,features,native,info,query_ranges,T,N,fcache
    if query.ndim!=2 or reference.ndim!=2 or query.shape[0]!=4 or reference.shape[0]!=4:
        raise ValueError("Expected arrays shaped (4, n_samples)")
    mask=np.asarray(mask,dtype=bool)
    if mask.ndim not in (1,2) or mask.shape[-1]!=query.shape[1]//32 or (mask.ndim==2 and mask.shape[0]!=4):
        raise ValueError("Expected the observed per-second mask for this query")
    queries=[(query,mask)];features=[];native=[];info=[];query_ranges=[];fcache={}
    prepare();T=np.stack(features);N=np.stack(native);T.flags.writeable=False;N.flags.writeable=False
    peaks=all_coarse(signal_features(reference)[1][1])
    result=compact(*verify(peaks,reference),peaks)[0]
    return {"template_sources":info,"comparison":result}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--query",required=True,type=Path,help="NPZ with original normalized 32 Hz array x")
    p.add_argument("--mask",required=True,type=Path,help="NPZ with the observed per-second signal_valid_1s mask")
    p.add_argument("--reference",required=True,type=Path,help="NPZ with normalized 32 Hz reference x")
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    with np.load(a.query,allow_pickle=False) as q,np.load(a.mask,allow_pickle=False) as m,np.load(a.reference,allow_pickle=False) as r:
        output=compare(q["x"],m["signal_valid_1s"],r["x"])
    a.output.write_text(json.dumps(output,indent=2,allow_nan=False)+"\n",encoding="utf8")

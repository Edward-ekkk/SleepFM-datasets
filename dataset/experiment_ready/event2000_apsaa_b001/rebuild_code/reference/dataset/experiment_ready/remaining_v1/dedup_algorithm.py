"""Executed duplicate-screen arithmetic, without protected manifests or paths.

Templates are selected from signals only. Clear FFT_CACHE before using a new
coarse template matrix; the production job uses one immutable matrix per run.
Use ExactLagFFTCache(mode="full"). All returned native lags must be retained.
Single respiratory correlation >=.95 remains a candidate for review; a shared
lag with two respiratory leads >.995 is strong evidence, not person identity.
"""
from collections import OrderedDict
import hashlib
import numpy as np
import scipy.signal as ss
from scipy.fft import rfft,irfft,next_fast_len
COARSE_SECONDS=10
FFT_CACHE={}

def signal_features(x):
    x=np.asarray(x,dtype=np.float32)
    n=x.shape[1]//32
    means=x[:,:n*32].reshape(4,n,32).mean(axis=2,dtype=np.float64).astype(np.float32)
    thor=x[2,:n*32]
    envelope=np.abs(np.diff(thor,prepend=thor[:1])).reshape(n,32).mean(axis=1,dtype=np.float64).astype(np.float32)
    return means,np.stack([means[1],envelope])

def coarse(x):
    n=x.shape[-1]//COARSE_SECONDS
    return x[...,:n*COARSE_SECONDS].reshape(*x.shape[:-1],n,COARSE_SECONDS).mean(axis=-1,dtype=np.float64).astype(np.float32)

def fingerprint(x):
    y=np.asarray(x,dtype='<f4')
    return hashlib.sha256(y.tobytes()).hexdigest()

def all_peaks(series,templates,kind):
    # Copy of the reviewed coarse method, with no per-template peak truncation.
    y=np.asarray(series,np.float32);good=np.isfinite(y);y=np.where(good,y,0);y=y-y.mean(dtype=np.float64);m=templates.shape[1]
    nfft=next_fast_len(len(y)+m-1);key=(kind,nfft)
    if len(FFT_CACHE)>10:FFT_CACHE.clear()
    if key not in FFT_CACHE:FFT_CACHE[key]=rfft(templates[:,::-1],n=nfft,axis=1,workers=1)
    a=irfft(FFT_CACHE[key]*rfft(y,nfft),n=nfft,axis=1,workers=1)[:,m-1:len(y)]
    yd=y.astype(np.float64);ps=np.r_[0,np.cumsum(yd)];p2=np.r_[0,np.cumsum(yd*yd)];var=np.maximum(0,p2[m:]-p2[:-m]-(ps[m:]-ps[:-m])**2/m)
    invalid=np.r_[0,np.cumsum(~good)];valid=(invalid[m:]-invalid[:-m])==0;den=np.sqrt(var)
    a=np.divide(np.abs(a),den[None,:],out=np.zeros_like(a),where=(den>1e-12)[None,:]);a[:,~valid]=0;np.clip(a,0,1,out=a)
    threshold=.90 if kind==0 else .85;peaks=[]
    for q,row in enumerate(a):
        ids=ss.find_peaks(row,height=threshold)[0].tolist()
        if row[0]>=threshold and (len(row)==1 or row[0]>=row[1]):ids.append(0)
        if len(row)>1 and row[-1]>=threshold and row[-1]>=row[-2]:ids.append(len(row)-1)
        peaks.extend((q,i*10,float(row[i])) for i in sorted(set(ids),key=lambda i:-float(row[i])))
    return a.max(axis=1),peaks,[]

class ExactLagFFTCache:
    """Process-local bounded LRU; pass the stable source template_id as key.

    A separate instance per worker avoids synchronization. Cached entries keep
    the source view alive and verify its buffer identity, shape and dtype.
    The caller must keep the template payload immutable, as in the audit.
    """
    def __init__(self,max_bytes=128*1024**2,mode='full'):
        if mode not in ('full','valid'):raise ValueError('mode must be full or valid')
        self.mode=mode;self.max_bytes=int(max_bytes);self.cache=OrderedDict()
        self.bytes=0;self.hits=0;self.misses=0;self.evictions=0;self.peak_bytes=0

    def _entry(self,template,nfft,template_key):
        source=np.asarray(template);m=source.shape[1]
        identity=(source.__array_interface__['data'][0],source.shape,source.strides,source.dtype.str)
        key=(template_key if template_key is not None else identity,identity,nfft)
        if key in self.cache:
            item=self.cache.pop(key);self.cache[key]=item;self.hits+=1;return item
        self.misses+=1
        centered=np.array(source[[0,2,3]],dtype=np.float64,copy=True,order='C')
        finite=np.isfinite(centered).all(axis=1)
        centered[~finite]=0
        centered-=centered.mean(axis=1,keepdims=True)
        # Match the old per-row np.linalg.norm accumulation, rather than changing
        # it to axis-wise sum-of-squares with another summation order.
        norms=np.array([np.linalg.norm(row) for row in centered])
        usable=finite&(norms>=1e-12)
        spectrum=rfft(centered[:,::-1],n=nfft,axis=1,workers=1)
        item={'source_owner':source,'centered':centered,'norms':norms,
              'usable':usable,'spectrum':spectrum,'samples':m}
        item['bytes']=sum(item[k].nbytes for k in ['centered','norms','usable','spectrum'])
        while self.cache and self.bytes+item['bytes']>self.max_bytes:
            _,expired=self.cache.popitem(last=False);self.bytes-=expired['bytes'];self.evictions+=1
        if item['bytes']<=self.max_bytes:
            self.cache[key]=item;self.bytes+=item['bytes'];self.peak_bytes=max(self.peak_bytes,self.bytes)
        return item

    def curves(self,window,template,template_key=None):
        """Return3x(N-M+1) absolute Pearson curves in Flow,Thor,Abdo order."""
        window=np.asarray(window);template=np.asarray(template)
        if window.ndim!=2 or template.ndim!=2 or window.shape[0]!=4 or template.shape[0]!=4:
            raise ValueError('four-channel arrays required')
        n=window.shape[1];m=template.shape[1]
        if n<m:raise ValueError('window shorter than template')
        nfft=next_fast_len(n+m-1 if self.mode=='full' else n,real=True)
        item=self._entry(template,nfft,template_key)
        y=np.array(window[[0,2,3]],dtype=np.float64,copy=True,order='C')
        finite=np.isfinite(y).all(axis=1);usable=finite&item['usable']
        y[~finite]=0
        y-=y.mean(axis=1,keepdims=True)
        dots=irfft(rfft(y,n=nfft,axis=1,workers=1)*item['spectrum'],n=nfft,axis=1,workers=1)[:,m-1:n]
        sums=np.concatenate([np.zeros((3,1)),np.cumsum(y,axis=1)],axis=1)
        squares=np.concatenate([np.zeros((3,1)),np.cumsum(y*y,axis=1)],axis=1)
        variance=np.maximum(0,squares[:,m:]-squares[:,:-m]-(sums[:,m:]-sums[:,:-m])**2/m)
        denominator=item['norms'][:,None]*np.sqrt(variance)
        result=np.divide(np.abs(dots),denominator,out=np.zeros_like(dots),where=(denominator>1e-12)&usable[:,None])
        np.clip(result,0,1,out=result)
        return result

    def statistics(self):
        return {'mode':self.mode,'entries':len(self.cache),'bytes':self.bytes,
                'peak_bytes':self.peak_bytes,'max_bytes':self.max_bytes,
                'hits':self.hits,'misses':self.misses,'evictions':self.evictions}

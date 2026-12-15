"""Separate short endpoint touches from runs lasting at least a second.

Duration strata follow the historical three-record probe. Descriptive only.
For each window use the longest intersecting same-channel, same-sign run.
"""
import numpy as np

def lengths(sequence):
    # Return the length of the whole same-sign run for each nonzero sample.
    changes=np.flatnonzero(np.r_[True,sequence[1:]!=sequence[:-1],True])
    lens=np.diff(changes)
    weight=np.where(sequence[changes[:-1]]==0,0,lens)
    return np.repeat(weight,lens)

def summarize(hits,starts,labels):
    per_channel=np.stack([lengths(x).reshape(-1,32).max(axis=1) for x in hits.values()])
    peak=per_channel.max(axis=0)
    duration=peak[starts[:,None]+np.arange(80)].max(axis=1)
    intervals=(("none",0,1),("single",1,2),("2_to_31",2,32),("32_to_319",32,320),("320_or_more",320,np.inf))
    out={}
    for key,lo,hi in intervals:
        selected=(duration>=lo)&(duration<hi)
        out[key]=dict(positive=int((selected&(labels==1)).sum()),
                      negative=int((selected&(labels==0)).sum()),
                      unknown=int((selected&(labels==-1)).sum()))
    return out

def controls():
    assert lengths(np.array([0,-1,-1,1,0,0,1,1,1],dtype=np.int8)).tolist()==[0,2,2,1,0,0,3,3,3]
    a=np.zeros(160*32,dtype="i1")
    a[2*32-1:3*32-1]=1
    a[-1]=-1
    b=summarize({"a":a},np.array([0,80]),np.array([1,-1]))
    assert b["32_to_319"]["positive"]==1 and b["single"]["unknown"]==1
    assert lengths(np.r_[np.ones(31),-np.ones(31)]).max()==31
    return True

if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    print(controls())

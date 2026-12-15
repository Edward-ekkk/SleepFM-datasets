"""Small synthetic checks of EDF layout and window boundaries. No patient data."""
import numpy as np
from hashlib import sha256
from endpoint_audit import read_edf,analyze,KEYS
from run_lengths import controls

def test_geometry():
    # Starts are 900,910,...,990. Edges are inclusive on left, exclusive on right.
    d=1970
    starts=np.arange(900,1000,10)
    labels=np.array([1,-1,0,1,0,0,0,1,0,1])
    signals={k:np.zeros(d*32,dtype=np.int8)for k in KEYS}
    valid=np.ones(d,bool)
    ref=dict(ordinal=0,seconds=d,channels={k:dict(samples=0)for k in KEYS},counts=[10,10,9,4])
    signals["Flow"][899*32+31]=1
    signals["Flow"][980*32]=-1
    signals["Abdo"][980*32]=1
    signals["Thor"][1070*32]=1
    ref["channels"]["Flow"]["samples"]=2
    ref["channels"]["Abdo"]["samples"]=1
    ref["channels"]["Thor"]["samples"]=1
    row=analyze(ref,signals,valid,starts,labels,labels>=0)
    assert row["seconds_at_either_limit"]==3 and row["newly_masked_after_trim"]==1
    assert row["input_windows_after"]==2 and row["known_after"]==2
    assert row["removed_known_target_hit"]==1 and row["removed_known_context_only"]==6
    assert row["positive_after"]==2 and row["unknown_after"]==0

def test_edf():
    names=["Chest","Extra","Abdomen","Flow"]
    counts=[32,1,32,32]
    d=3
    buf=bytearray(b" "*(256*5))
    def put(start,n,value):
        buf[start:start+n]=str(value).ljust(n).encode("ascii")
    for offset,width,value in [(184,8,len(buf)),(236,8,d),(244,8,1),(252,4,4)]:
        put(offset,width,value)
    for j in range(4):
        for off,width,value in [(0,16,names[j]),(104,8,-1000),(112,8,1000),(120,8,-32768),(128,8,32767),(216,8,counts[j])]:
            put(256+off*4+j*width,width,value)
    data=[np.zeros((d,n),dtype="<i2")for n in counts]
    data[0][1,4]=-32768
    data[3][2,0]=32767
    raw=bytes(buf)+np.hstack(data).astype("<i2").tobytes()
    channels={k:dict(index=j,name=names[j],physical_min=-1000,physical_max=1000,digital_min=-32768,digital_max=32767,
                     samples_per_record=32,i32=sha256(data[j].astype("<i4").tobytes()).hexdigest())for k,j in zip(KEYS,[3,0,2])}
    spec=dict(edf=sha256(raw).hexdigest(),seconds=d,channels=channels)
    result=read_edf(raw,spec)
    assert result["Flow"][64]==1 and result["Thor"][36]==-1
    assert sum(np.count_nonzero(v)for v in result.values())==2
    try:
        read_edf(raw[:-2],spec)
    except ValueError:
        return
    raise AssertionError("Truncated input accepted")

if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    test_edf()
    test_geometry()
    assert controls()
    print("Synthetic checks passed")

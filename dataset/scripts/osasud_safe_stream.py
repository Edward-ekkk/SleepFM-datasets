"""Restricted, compact deserialization of the statically audited OSASUD pickle.

Only the15 observed safe data-construction globals are allowed. Bulk ndarray
payloads are spooled to disk; memo slots never referenced by the pickle are
discarded, preserving the original object graph while avoiding51million retained
temporary objects. No notebook or arbitrary pickle callable is executed.
"""
import argparse,collections,functools,gc,importlib,json,math,mmap,os,pickle,time
from pathlib import Path
import numpy as np,pandas as pd
from pandas.core.internals.blocks import new_block
from pandas._libs.internals import BlockPlacement
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'qc/OSASUD';SPOOL=ROOT/'scratch/OSASUD';SPOOL.mkdir(parents=True,exist_ok=True)
STATE={}

class SelectiveMemo:
    def __init__(self,used):self.used=used;self.data={};self.count=0
    def __len__(self):return self.count
    def __setitem__(self,k,v):
        if k in self.used:self.data[k]=v
        self.count=max(self.count,k+1)
    def __getitem__(self,k):return self.data[k]

class ArrayProxy:
    __slots__=('shape','dtype','offset','nbytes','objects','fortran')
    def __setstate__(self,s):
        if not isinstance(s,tuple) or len(s)!=5:raise pickle.UnpicklingError('Unexpected ndarray state')
        version,shape,dtype,fortran,payload=s
        if version!=1 or not isinstance(dtype,np.dtype):raise pickle.UnpicklingError('Invalid ndarray version/dtype')
        self.shape=tuple(int(x) for x in shape);self.dtype=dtype;self.fortran=bool(fortran);self.offset=-1;self.nbytes=0;self.objects=None
        if any(x<0 for x in self.shape):raise pickle.UnpicklingError('Negative ndarray shape')
        if dtype.hasobject:
            if dtype.kind!='O' or not isinstance(payload,list) or len(payload)!=math.prod(self.shape):raise pickle.UnpicklingError('Unsupported object array')
            self.objects=payload
        else:
            if not isinstance(payload,(bytes,bytearray)) or len(payload)!=math.prod(self.shape)*dtype.itemsize:raise pickle.UnpicklingError('Invalid numeric array payload length')
            if dtype.kind not in 'biufcMmSU':raise pickle.UnpicklingError('Unsupported numeric dtype')
            self.offset=STATE['stream'].tell();self.nbytes=len(payload);STATE['stream'].write(payload)
        STATE['arrays']+=1
        if STATE['arrays']%500000==0:print(json.dumps({'arrays_spooled':STATE['arrays'],'spool_bytes':STATE['stream'].tell(),'elapsed_s':round(time.monotonic()-STATE['start'])}),flush=True)
        if STATE.get('max_arrays') and STATE['arrays']>=STATE['max_arrays']:raise StopIteration('bounded shape probe complete')
    def to_numpy(self):
        if self.objects is not None:return np.asarray(self.objects,dtype=object).reshape(self.shape,order='F' if self.fortran else 'C')
        STATE['stream'].flush()
        if not math.prod(self.shape):return np.empty(self.shape,dtype=self.dtype)
        return np.memmap(STATE['path'],dtype=self.dtype,mode='r',offset=self.offset,shape=self.shape,order='F' if self.fortran else 'C')

def safe_reconstruct(cls,shape,code):
    if cls is not np.ndarray or not isinstance(shape,tuple):raise pickle.UnpicklingError('Unsupported ndarray constructor')
    return ArrayProxy()

def find_arrays(value):
    if isinstance(value,ArrayProxy):return [value]
    if isinstance(value,dict):return [a for v in value.values() for a in find_arrays(v)]
    if isinstance(value,(list,tuple)):return [a for v in value for a in find_arrays(v)]
    return []

class SafeDatetimeArray:
    def __setstate__(self,state):self.state=state
    def to_pandas(self):
        arrays=find_arrays(self.state)
        if len(arrays)!=1:raise pickle.UnpicklingError('Unexpected datetime state')
        a=arrays[0].to_numpy()
        if a.dtype.kind not in 'Mm':raise pickle.UnpicklingError('Datetime payload has invalid dtype')
        return pd.array(a.reshape(-1)).reshape(a.shape)

def safe_unpickle_ndarray_backed(cls,checksum,state):
    if cls is not SafeDatetimeArray:raise pickle.UnpicklingError('Only declared DatetimeArray permitted')
    obj=SafeDatetimeArray()
    if state is not None:obj.__setstate__(state)
    return obj

class SafeBooleanArray:
    def __setstate__(self,state):self.state=state
    def to_pandas(self):
        if not isinstance(self.state,dict) or set(self.state)-{'_data','_mask','_cache','_dtype'}:raise pickle.UnpicklingError('Unexpected BooleanArray state')
        if '_dtype'in self.state and not isinstance(self.state['_dtype'],pd.BooleanDtype):raise pickle.UnpicklingError('Invalid BooleanArray dtype')
        return pd.arrays.BooleanArray(self.state['_data'].to_numpy(),self.state['_mask'].to_numpy())

def safe_new_block(values,placement,ndim=2):
    if ndim!=2:raise pickle.UnpicklingError('Unexpected block dimension')
    if isinstance(values,ArrayProxy):values=values.to_numpy()
    elif isinstance(values,(SafeDatetimeArray,SafeBooleanArray)):values=values.to_pandas()
    if isinstance(placement,ArrayProxy):placement=placement.to_numpy()
    return new_block(values,placement=BlockPlacement(placement),ndim=ndim)

class SafePartial:
    def __init__(self,func,*args,**kwargs):self.__setstate__((func,args,kwargs,None))
    def __setstate__(self,state):
        func,args,kwargs,namespace=state
        if func is not safe_new_block or namespace not in (None,{}) or set(kwargs)-{'ndim'}:raise pickle.UnpicklingError('Unexpected partial callable/state')
        self.args=args;self.kwargs=kwargs
    def __call__(self,*args,**kwargs):return safe_new_block(*self.args,*args,**(self.kwargs|kwargs))

def safe_new_index(cls,attrs):
    if cls is not pd.Index or not isinstance(attrs,dict):raise pickle.UnpicklingError('Unexpected Index reconstruction')
    attrs={k:(v.to_numpy() if isinstance(v,ArrayProxy) else v) for k,v in attrs.items()}
    return pd.core.indexes.base._new_Index(cls,attrs)

ALLOWED={
 ('pandas.core.frame','DataFrame'):pd.DataFrame,
 ('pandas.core.internals.managers','BlockManager'):pd.core.internals.managers.BlockManager,
 ('functools','partial'):SafePartial,
 ('pandas.core.internals.blocks','new_block'):safe_new_block,
 ('numpy.core.multiarray','_reconstruct'):safe_reconstruct,
 ('numpy','ndarray'):np.ndarray,('numpy','dtype'):np.dtype,
 ('pandas._libs.arrays','__pyx_unpickle_NDArrayBacked'):safe_unpickle_ndarray_backed,
 ('pandas.core.arrays.datetimes','DatetimeArray'):SafeDatetimeArray,
 ('builtins','slice'):slice,
 ('pandas.core.arrays.boolean','BooleanArray'):SafeBooleanArray,
 ('pandas.core.arrays.boolean','BooleanDtype'):pd.BooleanDtype,
 ('pandas.core.indexes.base','_new_Index'):safe_new_index,
 ('pandas.core.indexes.base','Index'):pd.Index,
 ('pandas.core.indexes.numeric','Int64Index'):pd.Index,
}

class RestrictedStreamUnpickler(pickle._Unpickler):
    def find_class(self,module,name):
        try:return ALLOWED[(module,name)]
        except KeyError:raise pickle.UnpicklingError(f'Forbidden pickle global {module}.{name}')
    def persistent_load(self,pid):raise pickle.UnpicklingError('Persistent IDs forbidden')

def load_compact(max_arrays=None):
    audit=json.loads((OUT/'static_pickle_audit.json').read_text())
    assert audit['static_audit_complete'] and not audit['unresolved_stack_globals']
    assert {(r['module'],r['name']) for r in audit['globals']}==set(ALLOWED)
    ids=np.load(OUT/'referenced_memo_ids.npy',allow_pickle=False);memo=SelectiveMemo(set(map(int,ids)))
    path=SPOOL/('bounded_probe.bin' if max_arrays else 'numeric_payloads.bin');stream=path.open('wb',buffering=4*1024*1024)
    STATE.clear();STATE.update(stream=stream,path=path,arrays=0,start=time.monotonic(),max_arrays=max_arrays)
    try:
        with (ROOT/'raw/OSASUD/dataset_OSAS.pickle').open('rb') as f:
            unpickler=RestrictedStreamUnpickler(f);unpickler.memo=memo;frame=unpickler.load()
        stream.flush()
        assert isinstance(frame,pd.DataFrame)
        return frame
    except BaseException:
        stream.close();raise

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--max-arrays',type=int);args=ap.parse_args()
    try:df=load_compact(args.max_arrays)
    except StopIteration:
        print(json.dumps({'probe_complete':True,'arrays':STATE['arrays'],'spool_bytes':STATE['path'].stat().st_size,'source_code_executed':False}),flush=True);return
    report={'dataframe_shape':df.shape,'columns':df.columns.tolist(),'dtypes':list(map(str,df.dtypes)),'arrays':STATE['arrays'],'spool_bytes':STATE['path'].stat().st_size,'restricted_global_whitelist_size':len(ALLOWED),'source_code_executed':False,'plain_pickle_load_used':False}
    (OUT/'safe_deserialization_summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
    # Detailed safe numeric export/QC is imported only from our own workspace.
    from export_osasud_hdf5 import checkpoint,run
    checkpoint(df,STATE);del df;gc.collect();run()
    STATE['stream'].close()
if __name__=='__main__':main()

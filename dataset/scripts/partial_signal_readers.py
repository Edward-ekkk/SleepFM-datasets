"""Native readers for partial datasets. No fabricated apnea labels or missing channels.

These functions preserve native clocks and calibration. They are not the
TimeBase training loader and never imply full training admission.
"""
from pathlib import Path
import csv, re
import numpy as np


def read_wfdb16(stem,require_initial_sample=True):
    """Read single-file format 16; diagnostic mode records source init mismatches.

    Full byte extent and channel checksums are always required. Disabling the
    initial-sample check never rewrites the header or changes the sample clock.
    """
    stem=Path(stem)
    lines=[x for x in stem.with_suffix('.hea').read_text('ascii').splitlines() if x and not x.startswith('#')]
    head=lines[0].split();channels=int(head[1]);fs=float(head[2]);count=int(head[3])
    details=[x.split() for x in lines[1:1+channels]]
    if len(details)!=channels or any(x[1]!='16' for x in details) or len({x[0] for x in details})!=1:
        raise ValueError('Reader supports only verified single-file format 16, no offsets or variable samples')
    path=stem.parent/details[0][0]
    if path.stat().st_size!=count*channels*2:raise ValueError('WFDB byte extent mismatch')
    digital=np.fromfile(path,dtype='<i2').reshape(count,channels)
    columns=[];units=[];calibration=[];initial_mismatches=[];signals=np.empty(digital.shape,dtype='float64')
    for i,line in enumerate(details):
        match=re.fullmatch(r'([0-9.eE+-]+|NaN)(?:\((-?\d+)\))?/(.+)',line[2],re.IGNORECASE)
        if not match:raise ValueError('Unverified WFDB calibration syntax')
        gain=float(match[1]);baseline=int(match[2]) if match[2] is not None else int(line[4]);unit=match[3]
        calibrated=bool(np.isfinite(gain) and gain>0)
        if int(digital[0,i])!=int(line[5]):
            initial_mismatches.append({'channel_index':i,'declared':int(line[5]),'actual':int(digital[0,i])})
            if require_initial_sample:raise ValueError('WFDB initial sample mismatch')
        checksum=int(np.sum(digital[:,i].astype('int64')))%65536
        if checksum!=int(line[6])%65536:raise ValueError('WFDB per-channel checksum mismatch')
        if calibrated:signals[:,i]=(digital[:,i].astype('float64')-baseline)/gain
        else:signals[:,i]=np.nan
        signals[digital[:,i]==-32768,i]=np.nan
        columns.append(' '.join(line[8:]).rstrip(','));units.append(unit);calibration.append({'gain':gain if np.isfinite(gain) else None,'baseline':baseline,'physical_calibration_valid':calibrated})
    return {'signals':signals,'digital':digital,'columns':columns,'units':units,'sampling_hz':fs,'time_seconds':np.arange(count)/fs,'calibration':calibration,'waveform_checksum_pass':True,'initial_sample_mismatches':initial_mismatches}


class NativeEdf:
    """Read classic EDF integer blocks, refusing invalid physical calibration.

    Empty-calibration channels are retained as digital evidence but cannot be
    requested as physiological measurements. The source file is never repaired.
    """
    def __init__(self,path):
        self.path=Path(path)
        with self.path.open('rb') as f:
            head=f.read(256);n=int(head[252:256]);blob=f.read(n*256)
        if head[:8].strip()!=b'0' or head[192:236].strip():
            raise ValueError('Only inspected continuous classic EDF is supported')
        self.header_bytes=int(head[184:192]);self.records=int(head[236:244]);self.record_seconds=float(head[244:252])
        if self.header_bytes!=256*(n+1) or self.records<1 or self.record_seconds<=0:
            raise ValueError('Invalid EDF record geometry')
        self.fields={};offset=0
        for key,width in [('label',16),('transducer',80),('unit',8),('pmin',8),('pmax',8),('dmin',8),('dmax',8),('prefilter',80),('samples',8),('reserved',32)]:
            self.fields[key]=[blob[offset+i*width:offset+(i+1)*width].decode('ascii').strip() for i in range(n)];offset+=n*width
        self.samples=np.array([int(x) for x in self.fields['samples']]);self.offsets=np.r_[0,np.cumsum(self.samples)]
        if self.path.stat().st_size!=self.header_bytes+2*self.records*int(self.offsets[-1]):
            raise ValueError('EDF full byte extent mismatch')
        self.data=np.memmap(self.path,dtype='<i2',mode='r',offset=self.header_bytes,shape=(self.records,int(self.offsets[-1])))
    @property
    def labels(self):return self.fields['label']
    @property
    def duration_seconds(self):return self.records*self.record_seconds
    def info(self,label):
        i=self.labels.index(label)
        return {'label':label,'units':self.fields['unit'][i],'sampling_hz':self.samples[i]/self.record_seconds,'pmin':float(self.fields['pmin'][i]),'pmax':float(self.fields['pmax'][i]),'dmin':int(self.fields['dmin'][i]),'dmax':int(self.fields['dmax'][i])}
    def read(self,label,digital=False):
        i=self.labels.index(label);v=np.asarray(self.data[:,self.offsets[i]:self.offsets[i+1]]).reshape(-1).copy()
        if digital:return v
        info=self.info(label)
        if info['pmax']<=info['pmin'] or info['dmax']<=info['dmin']:
            raise ValueError(f'{label}: invalid or absent physical calibration; no signal substitution allowed')
        return (v.astype('float64')-info['dmin'])*(info['pmax']-info['pmin'])/(info['dmax']-info['dmin'])+info['pmin']
    def close(self):
        if getattr(self.data,'_mmap',None):self.data._mmap.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()


def load_boa_native(cache,record,airflow='PSG_THER'):
    """Load native calibrated four-channel arrays and separate human stages.

    Raises if any required input is absent/invalid. No respiratory event target
    is returned: BOAS stage labels cannot be used as apnea negatives.
    """
    if airflow not in ('PSG_THER','PSG_CAN'):
        raise ValueError('Airflow must be measured PSG_THER or PSG_CAN')
    if not re.fullmatch(r'sub-\d+',record):
        raise ValueError('Expected a BOAS sub-N recording identifier')
    root=Path(cache)
    # Accept the old acquisition cache or the new per-source data directory.
    if (root/'BOAS').is_dir():root=root/'BOAS'
    base=root/record/'eeg'/(record+'_task-Sleep_acq-psg')
    names=[airflow,'PSG_SPO2','PSG_THOR','PSG_ABD']
    with NativeEdf(str(base)+'_eeg.edf') as reader:
        arrays={name:reader.read(name) for name in names}
        frequencies={name:reader.info(name)['sampling_hz'] for name in names}
    with Path(str(base)+'_events.tsv').open(encoding='utf8',newline='') as f:
        stages=list(csv.DictReader(f,delimiter='\t'))
    return {'signals':arrays,'sampling_hz':frequencies,'manual_sleep_stage_rows':stages,'respiratory_events':None,'timebase_training_ready':False}


def load_bidmc_native(cache,record):
    """Native waveforms and numerics with original sample clocks; breaths are separate."""
    root=Path(cache)/'BIDMC'
    signal=read_wfdb16(root/record);numeric=read_wfdb16(root/(record+'n'))
    annotation=root/'bidmc_csv'/f'bidmc_{record[-2:]}_Breaths.csv'
    with annotation.open(encoding='utf8',newline='') as f:
        reader=csv.reader(f);columns=next(reader)
    breaths=np.genfromtxt(annotation,delimiter=',',skip_header=1,ndmin=2)
    return {'waveforms':signal,'numerics':numeric,'breath_annotation_sample_numbers':breaths,'annotation_columns':columns,'respiratory_apnea_events':None,'timebase_training_ready':False}


def load_native_csv(path,require_monotonic=True):
    """Inspect partial CSV; never sort, interpolate or remove bad-clock rows silently."""
    path=Path(path)
    with path.open(encoding='utf-8-sig',newline='') as f:
        columns=next(csv.reader(f))
    values=np.genfromtxt(path,delimiter=',',skip_header=1,ndmin=2,encoding='utf-8-sig')
    t=values[:,0];bad=np.where(~np.isfinite(t[1:])|~np.isfinite(t[:-1])|(np.diff(t)<=0))[0]
    if require_monotonic and len(bad):raise ValueError(f'Non-monotonic clock at {len(bad)} boundaries; use diagnostic mode only')
    return {'columns':columns,'values':values,'time_break_after_rows':bad,'respiratory_apnea_events':None,'timebase_training_ready':False}

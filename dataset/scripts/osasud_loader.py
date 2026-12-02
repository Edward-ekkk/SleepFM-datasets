"""Read numeric OSASUD HDF5 without unpickling. Event-only auxiliary task.

All sleep/wake targets are unknown. SpO2 is originally a one-second scalar;
repeating it to 32 Hz does not create extra temporal resolution. Native source
values and their masks remain in HDF5. No model training is performed here.
"""
import json
from pathlib import Path
import h5py
import numpy as np
from scipy.signal import resample_poly

ROOT=Path(__file__).resolve().parents[1]
CHANNELS=['Flow','SpO2','Thor','Abdo']
RESP=[('PSG_Flow',20),('PSG_Thorax',10),('PSG_Abdomen',10)]
EVENT_CODES={'NONE':0,'HYPOPNEA':1,'APNEA-OBSTRUCTIVE':2,'APNEA-CENTRAL':3,'APNEA-MIXED':4}

def patient_path(patient_id,root=ROOT):
    base=Path(root);name=f'patient_{patient_id}.h5'
    prepared=base/'processed/OSASUD_native'/name
    # Also accept the explicit publication directory during release validation.
    direct=base/'OSASUD_native'/name
    return prepared if prepared.exists() or not direct.exists() else direct

def time_axis(h):
    """Return elapsed ns from this record's beginning, never Unix/calendar time."""
    if 'time_since_record_start_ns' in h:
        return h['time_since_record_start_ns'],0
    if 'timestamp_ns' in h:
        source=h['timestamp_ns'];return source,int(source[0])
    raise KeyError('No supported record-relative time axis')

def resample_resp(values,hz):
    # Explicit ratios keep the exact 32-Hz grid and scipy's default finite FIR.
    divisor=np.gcd(32,hz)
    return resample_poly(np.asarray(values,np.float64).reshape(-1),32//divisor,hz//divisor,padtype='constant')

def load_native(patient_id,start_second=0,duration_seconds=80,root=ROOT):
    """Native signals/events and elapsed ns; no filtering or normalization.

    Public files store only time_since_record_start_ns. If explicitly pointed at
    an original local file, its calendar timestamps are converted to elapsed ns
    in memory and are not returned to the caller.
    """
    with h5py.File(patient_path(patient_id,root),'r') as h:
        start=int(start_second);stop=start+int(duration_seconds)
        axis,origin=time_axis(h)
        if start<0 or stop>len(axis):raise IndexError('Requested native interval is outside record')
        sl=slice(start,stop)
        wave={k:{'values':g['values'][sl], 'valid_mask':g['valid'][sl],
                 'sampling_hz':int(g.attrs['modal_samples_per_one_second_row'])} for k,g in h['waveforms'].items()}
        return {'patient_id':str(patient_id),'waveforms':wave,
                'scalars':{k:v[sl] for k,v in h['scalar'].items()},
                'scalar_valid_masks':{k:v[sl] for k,v in h['scalar_valid'].items()},
                'event':h['labels/event'].asstr()[sl], 'time_since_record_start_ns':axis[sl]-origin,
                'time_reference':'elapsed nanoseconds from the beginning of this record; not Unix time',
                'clinical_ahi_validated':False,'sleep_stage_or_TST_available':False}

def load_context(patient_id,context_index=0,root=ROOT,profile='strict_inference',normalize=True,fill_invalid=None):
    """32-Hz 4x2560 context -> 10 one-second event labels at offsets 40..49.

    Strict inference requires all four channels valid across the complete 80s.
    masked_event_auxiliary allows >=80% valid context with >=1 valid target sec.
    Neither profile supplies sleep labels or an AHI denominator.
    """
    indices={'strict_inference':'strict_inference_start_seconds',
             'masked_event_auxiliary':'masked_event_auxiliary_start_seconds'}
    if profile not in indices:raise ValueError('Unknown context profile')
    with h5py.File(patient_path(patient_id,root),'r') as h:
        p=h['project_event_auxiliary'];s=int(p[indices[profile]][context_index]);n=len(time_axis(h)[0])
        # Two real seconds on either side exceed the FIR support. Output is the
        # same interior grid as resampling the complete native channel.
        a=max(0,s-2);b=min(n,s+82);offset=(s-a)*32
        resp=[resample_resp(h['waveforms/'+col+'/values'][a:b],hz)[offset:offset+2560] for col,hz in RESP]
        spo=h['scalar/SpO2_'][s:s+80];spo_ok=h['scalar_valid/SpO2_'][s:s+80]
        x=np.vstack([resp[0],np.repeat(spo,32),resp[1],resp[2]])
        valid=np.isfinite(x);valid[1]&=np.repeat(spo_ok,32);x[~valid]=np.nan
        norm=json.loads(p.attrs['normalization_json'])
        if normalize:
            for ch in [0,2,3]:x[ch]=(x[ch]-norm['mean'][ch])/norm['std'][ch]
            x[1]=np.clip(x[1]/100.,0.,1.)
        if fill_invalid is not None:x=np.where(valid,x,float(fill_invalid))
        sl=slice(s+40,s+50);event=p['event_subtype_1s'][sl];known=p['event_known_1s'][sl]&p['four_channel_valid_1s'][sl]
        return {'signals':x,'valid_mask':valid,'channel_names':CHANNELS,'sampling_hz':32,
                'patient_id':str(patient_id),'context_start_seconds':s,'target_seconds':[s+40,s+50],
                'target_event_subtype':event,'target_event_binary':(event>0).astype(np.int8),
                'target_event_subtype_mask':known,'target_event_binary_mask':known,
                'target_sleepwake':np.full(10,-1,dtype=np.int8),'target_sleepwake_mask':np.zeros(10,dtype=bool),
                'target_joint_mask':np.zeros(10,dtype=bool),'clinical_ahi_validated':False,
                'sleep_stage_or_TST_available':False,'profile':profile,'normalization':norm if normalize else None}

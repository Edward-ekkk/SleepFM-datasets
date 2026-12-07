"""Read CapnoBase MAT v7.3 with MATLAB-empty semantics and untouched reference axes."""
import h5py,numpy as np

def native_value(dataset):
    if bool(dataset.attrs.get('MATLAB_empty',False)):return np.array([],dtype=float)
    a=dataset[()]
    if dataset.attrs.get('MATLAB_class')==b'char':return ''.join(chr(int(x)) for x in a.ravel())
    return np.asarray(a).reshape(-1)

def read_capnobase(path):
    with h5py.File(path,'r') as f:
        channels={};annotations={};references={}
        for name in ['co2','ecg','pleth']:
            values=native_value(f[f'signal/{name}/y']);fs=float(native_value(f[f'param/samplingrate/{name}'])[0])
            if fs<=0 or not np.isfinite(fs):raise ValueError('Invalid source sample rate')
            channels[name]={'values':values,'sampling_hz':fs,'relative_sample_time_seconds':np.arange(len(values))/fs}
        for name in ['co2/startinsp','co2/startexp','ecg/peak','pleth/peak','co2/artif','ecg/artif','pleth/artif']:
            annotations[name]=native_value(f['labels/'+name+'/x'])
        for name in ['rr/co2','hr/ecg','hr/pleth']:
            references[name]={'x_original_seconds':native_value(f['reference/'+name+'/x']),'y_original_values':native_value(f['reference/'+name+'/y'])}
        case=native_value(f['param/case/id']);units=native_value(f['labels/units/x']);ventilation=native_value(f['param/case/ventilation'])
    return {'case_id':case,'signals':channels,'source_annotation_positions':annotations,'source_annotation_position_units':units,'annotation_index_origin_verified':False,'reference_series':references,'source_ventilation':ventilation,'reference_clock_alignment_status':'HOLD_PUBLISHED_REFERENCE_AXIS_OFFSET_NOT_RESOLVED','apnea_event_truth':None,'timebase_training_ready':False}

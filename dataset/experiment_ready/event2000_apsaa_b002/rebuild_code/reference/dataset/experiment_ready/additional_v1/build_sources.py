"""Re-audit original insomnia MAT exports and PSG-IPA EDF/TAL, then prepare candidates.

Requires an acquisition directory containing the unchanged public source archives.
Never executes source code, changes original files, admits records, or chooses a split.
MAT/TXT clock inference is recorded but is insufficient for precise supervision.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import numpy as np
import scipy.io
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d
import pyedflib

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import CHANNELS, GEOMETRY, FS, rows, sha, strict_starts, make_targets

PROTOCOL = 'additional_native_window_v1'
POSITIVE = {'obstructive apnea', 'central apnea', 'mixed apnea', 'apnea',
            'hypopnea', 'central hypopnea', 'obstructive hypopnea'}
STAGES = {'Sleep stage W': 0, 'Sleep stage N1': 1, 'Sleep stage N2': 1,
          'Sleep stage N3': 1, 'Sleep stage R': 1, 'Sleep stage ?': -1, 'Sleep stage M': -1}


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')


def dump_rows(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(x, ensure_ascii=False, allow_nan=False)+'\n' for x in value), encoding='utf-8', newline='\n')


def array_sha(x):
    return hashlib.sha256(np.asarray(x, dtype='<f4').tobytes()).hexdigest()


def robust95(v):
    v = np.asarray(v, np.float64)
    if not len(v):
        return 0., 1.
    if len(v) == 1:
        return float(v[0]), 1.
    n = max(2, math.floor(.95*len(v)))
    selected = v[np.argsort(np.abs(v-v.mean()), kind='stable')[:n]]
    return float(selected.mean()), max(float(selected.std(ddof=1)), 1e-6)


def normalization(x, valid):
    joint = valid.all(axis=0) & np.isfinite(x).all(axis=0)
    stat = joint.copy()
    stat[:900*FS] = False
    stat[-900*FS:] = False
    moments = [robust95(x[i, stat]) if i != 1 else (0., 1.) for i in range(4)]
    mean, std = np.asarray(moments, np.float64).T
    y = ((x.astype(np.float64)-mean[:, None])/std[:, None]).astype(np.float32)
    y[1] = np.clip(x[1].astype(np.float64)/100, 0, 1).astype(np.float32)
    y[~valid] = np.nan
    return y, joint.reshape(-1, FS).all(axis=1), {
        'method': 'record_robust95_v1', 'fraction': .95, 'ddof': 1, 'epsilon': 1e-6,
        'mean': mean.tolist(), 'std': std.tolist(), 'statistics_valid_samples': int(stat.sum()),
        'statistics_interval_seconds': [900, x.shape[1]/FS-900],
        'statistics_mask': 'four-channel jointly signal-valid retained samples, no labels',
        'SpO2': 'physical percent divided100, clip0..1, native samples zero-order-held',
        'respiratory_output_clipping': False}


def save_signal(out, cache, record, x, valid):
    assert x.dtype == np.float32 and x.shape == valid.shape and x.shape[0] == 4 and x.shape[1] % FS == 0
    rid, ds = record['record_id'], record['dataset_id']
    directory = cache/ds
    directory.mkdir(parents=True, exist_ok=True)
    native = directory/(rid+'.npy')
    np.save(native, x, allow_pickle=False)
    np.save(directory/(rid+'.valid.npy'), valid, allow_pickle=False)
    y, valid1, norm = normalization(x, valid)
    starts, _ = strict_starts(valid1, y)
    frozen = out/'signals'/ds/(rid+'.npz')
    frozen.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(frozen, x=y, signal_valid_1s=valid1,
                        normalization_mean=np.asarray(norm['mean']), normalization_std=np.asarray(norm['std']))
    constants = [CHANNELS[i] for i in range(4) if not np.isfinite(x[i]).any()
                 or np.nanstd(x[i], dtype=np.float64) < 1e-12]
    record.update(signal_path=frozen.relative_to(out.parents[1]).as_posix(), signal_sha256=sha(frozen),
                  native_cache_path=str(native), native_cache_sha256=sha(native),
                  normalized_shape=list(y.shape), normalization=norm, input_geometry=GEOMETRY,
                  source_channel_sha256={c: array_sha(x[i]) for i,c in enumerate(CHANNELS)},
                  trimmed_channel_sha256={c: array_sha(x[i, 900*FS:-900*FS]) for i,c in enumerate(CHANNELS)},
                  invalid_samples_per_channel={c:int((~valid[i]).sum()) for i,c in enumerate(CHANNELS)},
                  constant_channels=constants, strict_inference_windows=len(starts),
                  four_channel_ready=not constants and bool(len(starts)),
                  inference_ready=False, event_training_ready=False, registry_state='PROVISIONAL',
                  protocol=PROTOCOL, split_assignment=None)
    return starts


def insomnia(acquisition, out, cache):
    raw = acquisition/'raw/respiration_insomnia'
    old = {r['subject_id']:r for r in rows(acquisition/'qc/respiration_insomnia/adapter_record_registry.jsonl')}
    qc = {r['subject_id']:r for r in rows(acquisition/'qc/respiration_insomnia/subject_signal_label_qc.jsonl')}
    plan = {r['file_name']:r for r in rows(acquisition/'catalog/core_respiration_insomnia.jsonl')}
    tar = shutil.which('bsdtar') or shutil.which('tar')
    assert tar and any(t in subprocess.check_output([tar, '--version']).decode().lower() for t in ['bsdtar','libarchive'])
    scratch = cache/'scratch'
    scratch.mkdir(parents=True, exist_ok=True)
    collected = {rid:[] for rid in qc}
    source_hashes = {}
    for channel, index, fs in [('FlowTh',0,32), ('SpO2',1,4), ('Thorax',2,32), ('Abdom',3,32)]:
        source = raw/(channel+'.rar')
        digest = sha(source)
        assert digest == plan[source.name]['sha256'] and source.stat().st_size == plan[source.name]['size_bytes']
        source_hashes[source.name] = digest
        by_member = defaultdict(list)
        for rid,row in qc.items():
            by_member[row['signals'][channel]['mat_member']].append(rid)
        for member, rids in by_member.items():
            temp = scratch/('current_'+channel+'.mat')
            with temp.open('wb') as stream:
                subprocess.run([tar, '-xOf', str(source), member], stdout=stream, stderr=subprocess.PIPE, check=True)
            data = scipy.io.loadmat(temp, simplify_cells=True)
            for rid in rids:
                info = qc[rid]['signals'][channel]
                values = np.asarray(data[info['mat_group']][info['mat_subject_key']]).ravel()
                assert len(values) == info['samples'] and len(values)/fs == old[rid]['signal_duration_s']
                n = len(values)*FS//fs
                folder = cache/'respiration_insomnia'
                folder.mkdir(exist_ok=True)
                target = folder/(rid+'.building.npy')
                maskfile = folder/(rid+'.building.valid.npy')
                mode = 'w+' if index == 0 else 'r+'
                x = np.lib.format.open_memmap(target, mode=mode, dtype=np.float32, shape=(4,n))
                valid = np.lib.format.open_memmap(maskfile, mode=mode, dtype=bool, shape=(4,n))
                good = np.isfinite(values)
                good &= ((values > 0)&(values <= 100)) if channel == 'SpO2' else (np.abs(values) < 999.99)
                x[index] = np.repeat(values, FS//fs).astype(np.float32)
                valid[index] = np.repeat(good, FS//fs)
                x.flush(); valid.flush(); del x, valid
                collected[rid].append({'canonical_channel':CHANNELS[index], 'source_channel':channel,
                                      'native_fs_hz':fs, 'source_archive':source.name, 'archive_sha256':digest,
                                      'native_float32_sha256':array_sha(values), 'native_samples':len(values),
                                      'native_invalid_samples':int((~good).sum()),
                                      'source_scale':'exported MAT scale; SpO2 percent; no invented voltage calibration'})
            del data
            assert temp.resolve().is_relative_to(scratch.resolve())
            temp.unlink()
            print(json.dumps({'source_decoded':channel,'member_subjects':len(rids)}), flush=True)
    records = []
    for rid in sorted(qc):
        folder=cache/'respiration_insomnia'
        x=np.load(folder/(rid+'.building.npy'), allow_pickle=False)
        valid=np.load(folder/(rid+'.building.valid.npy'), allow_pickle=False)
        assert len(collected[rid]) == 4
        r={'dataset_id':'respiration_insomnia','record_id':rid,'person_group_id':'respiration_insomnia:'+rid,
           'flow_modality':'thermal','source_format':'MAT vectors; no per-vector acquisition clock',
           'duration_seconds':x.shape[1]/FS,'channels':collected[rid],
           'source_signal_origin':'same-subject coexported vectors, sample0 convention; independent absolute sample0 unavailable',
           'source_signal_qc':'nonfinite, SpO2<=0/>100 and respiratory exported abs>=999.99 excluded at native sample resolution',
           'event_clock_ready':False,'manual_sleep_clock_ready':False,
           'label_hold_reasons':['MAT_sample0_has_no_independent_absolute_clock_anchor',
                                 'SpO2_estimated_offset_is_not_a_verified_subsample_error_bound'],
           'previous_alignment_status':old[rid]['alignment_status'],
           'previous_alignment_estimate_seconds':old[rid].get('txt_time_to_mat_shift_s'),
           'previous_reported_uncertainty_seconds_not_certified_bound':old[rid].get('time_uncertainty_s'),
           'references':[], 'source_url':'https://data.mendeley.com/datasets/zt4rgyf5yf/2',
           'license':'CC-BY-4.0','independent_participant_identity_verified':False}
        starts=save_signal(out, cache, r, x, valid)
        p=out/'plans/respiration_insomnia'/(rid+'.npz');p.parent.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(p, input_starts_seconds=starts)
        r.update(plan_path=p.relative_to(out.parents[1]).as_posix(), plan_sha256=sha(p))
        records.append(r)
        for suffix in ['.building.npy','.building.valid.npy']:
            tmp=(folder/(rid+suffix)).resolve()
            assert tmp.is_relative_to(cache.resolve());tmp.unlink()
        print(json.dumps({'prepared':rid,'strict_windows':len(starts),'event_clock':'HOLD'}),flush=True)
    dump(out/'evidence/insomnia_archive_integrity.json', source_hashes)
    return records


def decimal_tals(path):
    b=path.read_bytes(); ns=int(b[252:256]); hb=int(b[184:192]); nr=int(b[236:244])
    assert ns == 1 and b[256:272].decode().strip() == 'EDF Annotations'
    off=256+(16+80+8*5+80)*ns; spr=int(b[off:off+8]);assert len(b)==hb+nr*spr*2
    result=[]; timekeepers=[]
    for chunk in b[hb:].split(b'\x00'):
        if not chunk: continue
        fields=chunk.split(b'\x14'); timing=fields[0].split(b'\x15')
        onset=Decimal(timing[0].decode()); duration=Decimal(timing[1].decode()) if len(timing)>1 else Decimal(0)
        descriptions=[t.decode('utf-8') for t in fields[1:] if t]
        if not descriptions:timekeepers.append(str(onset))
        for description in descriptions:
            label,*channel=description.split('@@',1)
            result.append({'onset_decimal_seconds':str(onset), 'duration_decimal_seconds':str(duration),
                           'start_sample32':int((onset*FS).to_integral_value(rounding=ROUND_CEILING)),
                           'end_sample32':int(((onset+duration)*FS).to_integral_value(rounding=ROUND_CEILING)),
                           'label':label,'linked_channel':channel[0] if channel else ''})
    assert len(timekeepers)==nr, 'ONE_TIMEKEEPING_TAL_PER_ANNOTATION_RECORD_REQUIRED'
    return result,b[168:184],timekeepers


def psg_signals(source, row):
    with source.open('rb') as stream:head=stream.read(256)
    assert 'EDF+D' not in head[192:236].decode(), 'DISCONTINUOUS_EDF_NEEDS_SEPARATE_ALIGNMENT'
    x=[];valid=[];channels=[]
    with pyedflib.EdfReader(str(source)) as edf:
        names=edf.getSignalLabels()
        for name in CHANNELS:
            src=row['four_channel_mapping'][name];i=names.index(src);h=edf.getSignalHeader(i)
            raw=edf.readSignal(i,digital=True);physical=edf.readSignal(i);fs=int(edf.getSampleFrequency(i))
            previous=next(c for c in row['full_signal_qc']['channels'] if c['name']==src)
            digest=hashlib.sha256(np.asarray(raw,dtype='<i4').tobytes()).hexdigest()
            # The old catalog's decoder may use int16 or int32 for its digest;
            # original whole-file official hash is independently checked below.
            assert len(raw)==previous['samples'] and fs==previous['sampling_hz']
            good=np.isfinite(physical)
            good &= ((physical>0)&(physical<=100)) if name=='SpO2' else ((raw!=h['digital_min'])&(raw!=h['digital_max']))
            if fs==FS:y=physical;mask=good;method='none'
            elif name=='SpO2':
                assert FS%fs==0;y=np.repeat(physical,FS//fs);mask=np.repeat(good,FS//fs);method='zero_order_hold'
            else:
                assert fs%FS==0;down=fs//FS;y=resample_poly(physical,1,down)
                invalid=maximum_filter1d((~good).astype(np.uint8),size=20*down+1,mode='constant',cval=1)
                mask=~invalid.reshape(-1,down).any(axis=1);method='polyphase_with_full_FIR_support_mask'
            x.append(y.astype(np.float32));valid.append(mask)
            channels.append({'canonical_channel':name,'source_channel':src,'native_fs_hz':fs,'unit':h['dimension'],
                             'native_digital_int32_sha256':digest,'native_samples':len(raw),
                             'native_invalid_samples':int((~good).sum()),'resampling':method})
    return np.stack(x),np.stack(valid),channels,head[168:184]


def reference_plan(annotations, starts, n):
    positive=np.zeros(n,np.uint8);sleep=np.full(n,-1,np.int8);stage_seen=np.zeros(n,bool)
    offs=[r['start_sample32'] for r in annotations if r['label']=='Lights off']
    ons=[r['start_sample32'] for r in annotations if r['label']=='Lights on']
    assert len(offs)==len(ons)==1 and 0<=offs[0]<ons[0]<=n
    for row in annotations:
        a,b=row['start_sample32'],row['end_sample32'];label=row['label']
        assert 0<=a<=b<=n
        if label in STAGES:
            code=STAGES[label]
            assert not np.any(stage_seen[a:b]&(sleep[a:b]!=code)), 'CONFLICTING_STAGE_INTERVALS'
            sleep[a:b]=code;stage_seen[a:b]=True
        if label.lower() in POSITIVE:
            assert b>a;positive[a:b]=1
    tib=np.zeros(n,bool);tib[offs[0]:ons[0]]=True
    samples=sleep.reshape(-1,FS)
    sleep1=np.where((samples>=0).all(axis=1)&(samples==samples[:,:1]).all(axis=1),samples[:,0],-1).astype(np.int8)
    sleep1[~tib.reshape(-1,FS).all(axis=1)]=-1
    event_known=(tib&(sleep==1)).reshape(-1,FS).all(axis=1)
    return make_targets(starts, positive, event_known, sleep1), positive, event_known, sleep1


def psg(acquisition, out, cache):
    raw=acquisition/'raw/PSG_IPA'
    originals=rows(acquisition/'catalog/records_PSG_IPA.jsonl')
    scores=rows(acquisition/'catalog/scorings_PSG_IPA.jsonl')
    official={}
    for line in (raw/'SHA256SUMS.txt').read_text().splitlines():
        digest,name=line.split(maxsplit=1);official[name.lstrip('*')]=digest
    records=[];score_audit=[];exact_intervals=[]
    for row in originals:
        rid=row['record_id'];source=raw/row['source_file'];digest=sha(source)
        assert digest==row['source_edf_sha256']==official[row['source_file']]
        x,valid,channels,clock=psg_signals(source,row)
        r={'dataset_id':'PSG_IPA','record_id':rid,'person_group_id':'PSG_IPA:'+rid,
           'task':row['task'],'duration_seconds':x.shape[1]/FS,'channels':channels,
           'source_signal_sha256':digest,'source_bytes':source.stat().st_size,
           'source_file':row['source_file'],'flow_modality':'nasal_pressure',
           'event_clock_ready':True,'manual_sleep_clock_ready':True,
           'source_signal_origin':'continuous EDF sample0; annotation headers independently matched',
           'source_signal_qc':'SpO2 nonfinite/zero/>100 and each respiratory exact native ADC rail excluded; full downsample FIR support invalidated',
           'source_url':'https://physionet.org/content/psg-ipa/1.0.0/','license':'CC-BY-4.0',
           'independent_participant_identity_verified':False,'references':[]}
        starts=save_signal(out,cache,r,x,valid)
        plans={'input_starts_seconds':starts};annotations_by_setting={}
        for score in [s for s in scores if s['record_id']==rid]:
            src=raw/score['edf_file'];ann,aclock,timekeepers=decimal_tals(src)
            ahash=sha(src);assert ahash==official[score['edf_file']]
            clocks=[Decimal(t) for t in timekeepers]
            assert aclock==clock and clocks and clocks[0]==0
            assert clocks==sorted(clocks) and all(0<=t<=Decimal(x.shape[1])/FS for t in clocks)
            assert len(ann)==score['edf_annotations']
            assert Counter(a['label'] for a in ann)==Counter(score['safe_label_counts'])
            assert score['edf_text_match_within_csv_millisecond_precision']
            txt=raw/score['text_file'];thash=sha(txt);assert thash==official[score['text_file']]
            key=score['setting']+':'+str(score['scorer_id'] or 0)
            annotations_by_setting[key]=ann
            score_audit.append({'dataset_id':'PSG_IPA','record_id':rid,'reference':key,
                                'annotation_edf_sha256':ahash,'companion_txt_sha256':thash,
                                'clock_origin_header_equal':True,'first_timekeeping_TAL_zero':True,
                                'annotation_record_timekeeping_onsets_seconds':timekeepers,
                                'annotation_record_clock_scope':'Subsequent blocks retain absolute header-relative TAL times; no extra block offset is added.',
                                'all_source_TAL_rows_redecoded':len(ann),'companion_export_precision_previously_verified':True,
                                'exact_duplicate_TAL_rows':len(ann)-len({json.dumps(a,sort_keys=True) for a in ann}),
                                'authoritative_timing':'raw TAL Decimal ceil32, no float rounding or epsilon'})
        chosen=[]
        if row['task']=='Resp_events':
            chosen=[(k,k,'target_expert_rescoring' if not k.startswith('auto:') else 'algorithm_prefill_not_gold')
                    for k in sorted(annotations_by_setting)]
        elif row['task']=='Limb_movements':
            def relevant(ann):return sorted({(a['start_sample32'],a['end_sample32'],a['label']) for a in ann
                                           if a['label'].lower() in POSITIVE or a['label'] in STAGES or a['label'].startswith('Lights ')})
            baseline=relevant(annotations_by_setting['manual:1'])
            assert all(relevant(a)==baseline for k,a in annotations_by_setting.items() if not k.startswith('auto:')), 'CLINICAL_CONTEXT_CHANGED_ACROSS_EXPERT_SCORINGS'
            r['clinical_context_comparison']='Exact unique sample intervals equal across24expert views; duplicate TAL rows audited and unioned, never counted as independent events.'
            chosen=[('clinical_context','manual:1','fixed_clinical_context_not_independent_12_raters')]
        else:
            r['label_hold_reasons']=['respiratory_annotations_not_target_or_supplied_context_in_this_task']
        for index,(reference,source_reference,role) in enumerate(chosen):
            ann=annotations_by_setting[source_reference]
            target,_,_,_=reference_plan(ann, starts, x.shape[1])
            for k,v in target.items():
                if k!='input_starts_seconds':plans[f'v{index}_{k}']=v
            y=target['respiratory_target'];supervision=not reference.startswith('auto:')
            r['references'].append({'reference':reference,'source_reference':source_reference,'array_prefix':f'v{index}_',
                                    'label_role':role,'can_supervise_after_admission':supervision,
                                    'supervised_windows':int((y>=0).sum()),'class_counts':[int((y==i).sum()) for i in [0,1]],
                                    'automatic_is_gold_standard':False,'event_known_scope':'TIB and full-center known clinical sleep',
                                    'manual_sleep_role':'fixed clinical context, not independent rater restaging'})
            exact_intervals.append({'dataset_id':'PSG_IPA','record_id':rid,'reference':reference,
                                    'source_reference':source_reference,'rows':[a for a in ann if a['label'].lower() in POSITIVE or a['label'] in STAGES or a['label'].startswith('Lights ')]})
        p=out/'plans/PSG_IPA'/(rid+'.npz');p.parent.mkdir(parents=True,exist_ok=True)
        np.savez_compressed(p,**plans)
        r.update(plan_path=p.relative_to(out.parents[1]).as_posix(),plan_sha256=sha(p))
        records.append(r)
        print(json.dumps({'prepared':rid,'strict_windows':len(starts),'reference_views':len(chosen)}),flush=True)
    dump_rows(out/'evidence/psg_scoring_audit.jsonl',score_audit)
    dump_rows(out/'evidence/psg_exact_intervals.jsonl',exact_intervals)
    return records


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--acquisition-root',type=Path,required=True)
    parser.add_argument('--cohort',choices=['all','insomnia','psg'],default='all')
    args=parser.parse_args();acq=args.acquisition_root.resolve();out=Path(__file__).resolve().parent
    cache=acq/'qc/additional_v1/native';cache.mkdir(parents=True,exist_ok=True)
    private=cache.parent
    all_records=[]
    for name,fn in [('insomnia',insomnia),('psg',psg)]:
        path=private/(name+'_source_records.local.jsonl')
        if args.cohort in ['all',name]:dump_rows(path,fn(acq,out,cache))
        if path.exists():all_records.extend(rows(path))
    public=[{k:v for k,v in r.items() if k not in ['native_cache_path','native_cache_sha256']} for r in all_records]
    dump_rows(out/'source_records.jsonl',public)
    dump_rows(private/'source_records.local.jsonl',all_records)
    dump(out/'evidence/source_summary.json',{'status':'SOURCE_AUDIT_COMPLETE_NOT_ADMITTED',
          'records':len(public),'by_dataset':dict(Counter(r['dataset_id'] for r in public)),
          'four_channel_candidates':sum(r['four_channel_ready'] for r in public),
          'clocks':{'insomnia':'event/manual-sleep HOLD: signal-only offset estimate is not an independently anchored32Hz clock',
                    'PSG_IPA':'raw TAL Decimal, continuous PSG, equal header origin'},
          'original_source_files_modified':False,'automatic_labels_are_gold':False,
          'old_release_modified':False,'training_started':False})


if __name__=='__main__':main()

"""Reconstruct the frozen Athens pressure coverage on the original EDF/RML clocks.

Run on the source host. Per-night audit receipts remain private. The last pass
writes only aggregate.json for publication.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
import os
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import numpy as np
import pyedflib

BASE = Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')
HERE = Path(__file__).resolve().parent
NATIVE = BASE/'overnight_20261205_0420/athens_native'
SOURCE = BASE/'reference_code/dataset'
MANUAL = BASE/'ahi_manual_20261205/athens'
sys.path[:0] = [str(NATIVE), str(SOURCE)]
from evaluate_views import COMMON, ROSTER, get_native, load, member_sha, sha
from experiment_ready.remaining_v1.build_sources import edf_layout, resample

CHANNELS = ('Pressure', 'SpO2', 'Thor', 'Abdo')


def weighted_intervals(mask, starts, length):
    prefix = np.concatenate(([0], np.cumsum(mask, dtype=np.int64)))
    return prefix[starts + length] - prefix[starts]


def contexts(valid, starts, length):
    return np.stack([weighted_intervals(~v, starts, length) == 0 for v in valid])


def stage_clock(root, duration):
    stamps = root.findall('.//{*}UserStaging/{*}NeuroAdultAASMStaging/{*}Stage')
    known = np.zeros(duration, bool)
    sleep = np.zeros(duration, bool)
    for i, stamp in enumerate(stamps):
        start = float(stamp.get('Start'))
        end = float(stamps[i+1].get('Start')) if i+1 < len(stamps) else duration
        assert start.is_integer() and int(end) == end and 0 <= start < end <= duration
        kind = stamp.get('Type')
        assert kind in {'REM', 'NonREM1', 'NonREM2', 'NonREM3', 'Wake', 'Unknown', 'NotScored', 'Unscored'}
        known[int(start):int(end)] = kind not in {'Unknown', 'NotScored', 'Unscored'}
        sleep[int(start):int(end)] = kind in {'REM', 'NonREM1', 'NonREM2', 'NonREM3'}
    return known, sleep


def long_true(mask, minimum):
    bounds = np.flatnonzero(np.diff(np.r_[False, mask, False]))
    result = np.zeros_like(mask)
    for start, end in bounds.reshape(-1, 2):
        if end - start >= minimum:
            result[start:end] = True
    return result


def ceil_sample(relative, rate):
    return int((relative * rate).to_integral_value(rounding=ROUND_CEILING))


def numeric_quality(digital, physical, low, high, oxygen):
    if oxygen:
        return (physical > 1) & (physical <= 100)
    return (digital != low) & (digital != high)


def source_gate(index, offset, length, rate, failures):
    good = np.ones(length, bool)
    for start, end in failures.get(index, []):
        left = max(0, ceil_sample(start-offset, rate))
        right = min(length, ceil_sample(end-offset, rate))
        if right > left:
            good[left:right] = False
    return good


def safe_mask(good, physical, rate, n, oxygen):
    # The official mask builder adds two seconds of padding on either segment edge
    # only when respiratory inputs require polyphase resampling.
    return resample(physical, good, rate, n, oxygen=oxygen)[1]


def source_path(item):
    suffix = Path(item['source_path']).suffix.lower()
    return BASE/'quarantine/PSG_AUDIO/objects'/(item['official_md5']+suffix)


def commit(path, value):
    tmp = path.with_suffix('.partial')
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    os.replace(tmp, path)


def audit(task):
    row, reg, prior = task
    rid = row['record_id']
    save = HERE/'private'/(rid+'.json')
    if save.exists():
        return load(save)
    paired = BASE/'overnight_20261205_0420/athens/paired'
    folder, meta = get_native(row, reg, 'Pressure', paired, sorted((BASE/'qc').glob('PSG_AUDIO*')))
    expo = load(NATIVE/'run/receipts'/rid/'Pressure.exposure.json')
    assert member_sha(reg['source_files']) == row['source_members_sha256']
    assert sha(folder/'native_validation.json') == expo['native_validation_sha256']
    mask = np.load(folder/'signal_valid32.npy', mmap_mode='r')
    physical32 = np.load(folder/'signal_samples32.npy', mmap_mode='r')
    rml, = [item for item in reg['source_files'] if item['source_path'].lower().endswith('.rml')]
    rbytes = source_path(rml).read_bytes()
    assert hashlib.sha256(rbytes).hexdigest() == rml['sha256']
    root = ET.fromstring(rbytes)
    session, = root.findall('.//{*}Session')
    origin = datetime.fromisoformat(session.findtext('{*}RecordingStart'))
    duration = int(session.findtext('{*}Duration'))
    assert duration == meta['duration_seconds'] and mask.shape == physical32.shape == (4, duration*32)
    segments = session.findall('{*}Segments/{*}Segment')
    edfs = sorted((f for f in reg['source_files'] if f['source_path'].lower().endswith('.edf')), key=lambda f:f['source_path'])
    assert len(edfs) == len(segments) == len(meta['segments'])
    config = {int(e.get('EdfSignal')):e.findtext('{*}Label') for e in root.findall('.//{*}ChannelConfig/{*}Channels/{*}Channel')}
    failures = {}
    for e in root.findall('.//{*}ScoringData/{*}Events/{*}Event'):
        if e.get('Type') == 'ChannelFail':
            index = int(e.find('{*}ChannelFail').get('EdfSignal'))
            t = Decimal(e.get('Start'))
            failures.setdefault(index, []).append((t, t+Decimal(e.get('Duration'))))
    assert sum(map(len, failures.values())) == len(meta['device_channel_failure_intervals'])
    known, sleep = stage_clock(root, duration)
    assert sleep.sum() == prior['full_sleep_s']
    stats = Counter(nights=1, edf_segments=len(edfs), source_record_seconds=duration,
                    source_manual_sleep=float(sleep.sum()), original_rml_read=1)
    sample = Counter()
    frequencies = Counter()
    duration_valid = np.zeros(duration, bool)
    arrays = {k:np.zeros((4,duration), bool) for k in ('post','numeric','flags','edge','native','alt')}
    pmin1 = np.full(duration, np.nan)
    pmax1 = np.full(duration, np.nan)
    for edf, seg, segproof, chanproof in zip(edfs, segments, meta['segments'], meta['channels_by_segment']):
        path = source_path(edf)
        assert path.stat().st_size == edf['bytes']
        header, nr, record_sec, fields, sizes, raw_mem = edf_layout(path)
        seg_start = datetime.fromisoformat(seg.findtext('{*}StartTime'))
        assert datetime.strptime(header[168:184].decode(), '%d.%m.%y%H.%M.%S') == seg_start
        offset = (seg_start-origin).total_seconds()
        length = nr*record_sec
        assert offset.is_integer() and int(length) == length == int(seg.findtext('{*}Duration'))
        offset, length = int(offset), int(length)
        assert (offset, length) == (segproof['offset_seconds'], segproof['duration_seconds'])
        sec = slice(offset, offset+length)
        assert offset >= 0 and offset+length <= duration and not duration_valid[sec].any()
        duration_valid[sec] = True
        idx32 = slice(offset*32, (offset+length)*32)
        bounds = np.cumsum([0]+sizes)
        with pyedflib.EdfReader(str(path)) as independent:
            for k, (name, proof) in enumerate(zip(CHANNELS, chanproof)):
                i = proof['source_index']
                expected_name = ('CanFlow', 'SpO2', 'THO', 'ABD')[k]
                assert config[i] == expected_name and fields[0][i] == proof['source_channel']
                if k == 0:
                    assert fields[1][i].lower() == 'pressure' and fields[0][i] == 'Flow Patient'
                rate = sizes[i]/record_sec
                assert rate.is_integer() and rate == proof['native_fs_hz']
                rate = int(rate)
                frequencies[f'{name}_{rate}Hz_segments'] += 1
                raw = np.asarray(raw_mem[:,bounds[i]:bounds[i+1]]).reshape(-1)
                assert len(raw) == length*rate and hashlib.sha256(np.asarray(raw, dtype='<i2').tobytes()).hexdigest() == proof['digital_int16_sha256']
                pl, ph, dl, dh = (float(fields[j][i]) for j in (3,4,5,6))
                assert pl < ph and dl < dh
                phys = (raw.astype(np.float64)-dl)*(ph-pl)/(dh-dl)+pl
                assert np.isfinite(phys).all()
                for loc in (0, len(raw)//2, max(0,len(raw)-64)):
                    width = min(64,len(raw)-loc)
                    np.testing.assert_allclose(independent.readSignal(i,loc,width), phys[loc:loc+width], rtol=1e-10, atol=1e-10)
                numeric = numeric_quality(raw, phys, dl, dh, k==1)
                flag = source_gate(i, offset, len(raw), rate, failures)
                good = numeric & flag
                assert int((~good).sum()) == proof['native_invalid_samples']
                y, accepted, _ = resample(phys, good, rate, length*32, oxygen=k==1)
                assert np.array_equal(y,physical32[k,idx32]) and np.array_equal(accepted,mask[k,idx32])
                def secvalid(v): return v.reshape(length,-1).all(1)
                def source_time(v): return v.reshape(length,-1)[sleep[sec]].sum()/rate
                def render_time(v): return v.reshape(length,32)[sleep[sec]].sum()/32
                sample[f'{name}_native_numeric_valid_sleep_s'] += source_time(numeric)
                sample[f'{name}_native_device_unflagged_sleep_s'] += source_time(flag)
                sample[f'{name}_native_joint_valid_sleep_s'] += source_time(good)
                sample[f'{name}_resampled_valid_sleep_s'] += render_time(accepted)
                arrays['native'][k,sec] = secvalid(good)
                arrays['post'][k,sec] = secvalid(accepted)
                clean = np.ones_like(good)
                edge = safe_mask(clean, phys, rate, length*32, k==1)
                numeric32 = safe_mask(numeric, phys, rate, length*32, k==1) if not numeric.all() else edge
                flags32 = safe_mask(flag, phys, rate, length*32, k==1) if not flag.all() else edge
                # Invalid edge samples belong to their own cause, separate from payload QC.
                assert np.array_equal(accepted, numeric32 & flags32 & edge)
                arrays['edge'][k,sec] = secvalid(edge)
                arrays['numeric'][k,sec] = secvalid(numeric32 | ~edge)
                arrays['flags'][k,sec] = secvalid(flags32 | ~edge)
                if k == 0:
                    rail_long = long_true(raw == dl, rate) | long_true(raw == dh, rate)
                    sample['Pressure_native_rail_at_least_1s_sleep_s'] += source_time(rail_long)
                    sample['Pressure_native_rail_under_1s_sleep_s'] += source_time(~numeric & ~rail_long)
                    sample['Pressure_native_nonrail_device_flagged_sleep_s'] += source_time(numeric & ~flag)
                    alternative = safe_mask(~rail_long & flag, phys, rate, length*32, False)
                    assert np.all(~accepted | alternative)
                    arrays['alt'][k,sec] = secvalid(alternative)
                    pmin1[sec] = raw.reshape(length,rate).min(1)
                    pmax1[sec] = raw.reshape(length,rate).max(1)
                else:
                    arrays['alt'][k,sec] = secvalid(accepted)
    assert not mask.reshape(4,duration,32)[:,~duration_valid].any()
    assert np.array_equal(arrays['post'], mask.reshape(4,duration,32).all(2))
    edfsleep = (duration_valid & sleep).sum()
    stats['edfs_cover_sleep'] = float(edfsleep)
    stats['edfs_cover_wall_s'] = float(duration_valid.sum())
    stats['fully_decoded_finite_four_channels_sleep'] = float(edfsleep)
    stats['source_verified_channels'] = 4*len(edfs)
    stats['clock_gaps_nights'] = int(not duration_valid.all())
    stats['stage_unknown_seconds'] = int((~known).sum())
    stats['full_32hz_valid_joint_samples_sleep'] = float(mask.reshape(4,duration,32).all(0)[sleep].sum()/32)
    stats['full_1s_joint_valid_sleep'] = int((arrays['post'].all(0)&sleep).sum())
    stats['full_1s_joint_valid_before_resampling_sleep'] = int((arrays['native'].all(0)&sleep).sum())
    stats['trimmed_interval_sleep'] = int(sleep[900:-900].sum())
    starts = np.arange(900, duration-900-80+1, 10)
    w0 = weighted_intervals(sleep, starts+40, 10)
    fully_known = weighted_intervals(known, starts+40, 10) == 10
    w = w0 * fully_known
    def total(select): return int(np.dot(w, np.asarray(select,dtype=np.int64)))
    stats['geometric_center_sleep'] = int(w0.sum())
    stats['known_geometric_center_sleep'] = int(w.sum())
    q10 = contexts(arrays['post'], starts+40, 10)
    q80 = contexts(arrays['post'], starts, 80)
    native10 = contexts(arrays['native'], starts+40, 10)
    native80 = contexts(arrays['native'], starts, 80)
    assert np.array_equal(starts[q80.all(0)],np.load(MANUAL/'private_v3'/(rid+'_Pressure.npz'))['starts'])
    with np.load(NATIVE/'run/private'/rid/'Pressure.plan.npz') as z:
        assert np.array_equal(q80.all(0),z['valid'])
    stats['native_center10_joint_sleep'] = total(native10.all(0))
    stats['native_context80_joint_sleep'] = total(native80.all(0))
    center = stats['resampled_center10_joint_sleep'] = total(q10.all(0))
    frozen = stats['frozen_context80_joint_sleep'] = total(q80.all(0))
    assert frozen == prior['exact_sleep_observed_s'] and frozen <= center
    stats['outer_context_only_loss_after_center_valid'] = center-frozen
    full_starts = np.arange(0, duration-80+1, 10)
    full_w = weighted_intervals(sleep, full_starts+40, 10)*(weighted_intervals(known, full_starts+40, 10)==10)
    stats['no_15min_trim_otherwise_frozen_sleep'] = int(full_w[contexts(arrays['post'],full_starts,80).all(0)].sum())
    stats['short_pressure_rail_tolerance_sensitivity_sleep'] = total(contexts(arrays['alt'],starts,80).all(0))
    observed80 = weighted_intervals(duration_valid, starts, 80)==80
    stats['lost_due_to_no_edf_in_context_including_overlap'] = total(~observed80)
    sample.update({f'{name}_single_channel_center10_sleep':total(q10[i]) for i,name in enumerate(CHANNELS)})
    sample.update({f'{name}_single_channel_context80_sleep':total(q80[i]) for i,name in enumerate(CHANNELS)})
    waterfall = Counter()
    goodmask = np.ones(len(w),bool)
    for i,name in enumerate(CHANNELS):
        waterfall[f'{name}_first_failing_channel_loss'] = total(goodmask & ~q80[i])
        waterfall[f'{name}_only_failing_channel_loss'] = total(~q80[i] & np.delete(q80,i,axis=0).all(0))
        goodmask &= q80[i]
    loss_patterns = Counter()
    for code in range(16):
        required = np.array([(code >> i)&1 for i in range(4)],bool)[:,None]
        label = '+'.join(name for i,name in enumerate(CHANNELS) if required[i,0]) or 'none'
        loss_patterns[label] = total(((~q80)==required).all(0))
    assert sum(loss_patterns.values())==int(w.sum()) and loss_patterns['none']==frozen
    reasons = Counter()
    c = {k:contexts(v,starts,80) for k,v in arrays.items() if k in ('flags','numeric','edge')}
    for i,name in enumerate(CHANNELS):
        for key in c:
            reasons[f'{name}_{key}_loss_including_overlap'] = total(observed80 & ~c[key][i])
    latent = {'edf_gap':~observed80, 'resample_segment_edge':observed80 & ~c['edge'].all(0),
              'device_ChannelFail':observed80 & ~c['flags'].all(0), 'native_numeric_range_or_rails':observed80 & ~c['numeric'].all(0)}
    accumulated = np.zeros(len(w),bool)
    for name, bad in latent.items():
        reasons[name+'_including_overlap'] = total(bad)
        reasons[name+'_first_in_order'] = total(bad & ~accumulated)
        others = np.logical_or.reduce([v for k,v in latent.items() if k!=name])
        reasons[name+'_exclusive'] = total(bad & ~others)
        accumulated |= bad
    assert np.array_equal(~accumulated, q80.all(0))
    pflat = np.lib.stride_tricks.sliding_window_view(pmin1,80)[starts].min(1)==np.lib.stride_tricks.sliding_window_view(pmax1,80)[starts].max(1)
    reasons['source_pressure_constant_80s_valid_four_channels_sleep'] = total(pflat & q80.all(0))
    reasons['source_pressure_constant_80s_observed_before_QC_sleep'] = total(pflat & observed80)
    out = dict(stats=stats, sample=sample, waterfall=waterfall, combination=loss_patterns, reasons=reasons, frequencies=frequencies)
    for block in out.values():
        for k in block: block[k] = float(block[k])
    commit(save,out)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--limit',type=int)
    parser.add_argument('--stratified',action='store_true',help='Choose one record per pressure coverage band of the dominant adapter and include all six small-adapter records.')
    args = parser.parse_args()
    assert sha(SOURCE/'experiment_ready/common.py') == COMMON
    roster = BASE/'overnight_20261205_0420/athens/roster.json'
    assert sha(roster)==ROSTER
    rows = load(roster)['records']
    cache = load(MANUAL/'v3_outputs.private.json')
    selected = [r for r in rows if all(cache[r['record_id']][s]['fixed'] for s in ('Pressure','Thermistor'))]
    assert len(selected)==249
    def band(r):
        ref=cache[r['record_id']]['Pressure']
        return min(3,int(4*ref['exact_sleep_observed_s']/ref['full_sleep_s']))
    if args.stratified:
        versions=Counter(r['native_adapter'] for r in selected)
        main_adapter, amount=versions.most_common(1)[0]
        assert amount==243
        ordered=sorted(selected,key=lambda r:r['record_id'])
        selected=[next(r for r in ordered if r['native_adapter']==main_adapter and band(r)==b) for b in range(4)]
        selected.extend(r for r in ordered if r['native_adapter']!=main_adapter)
        assert len(selected)==10
    dataset = BASE/'staging/dataset/experiment_ready'
    regs = {r['record_id']:r for batch in {r['batch'] for r in rows} for r in map(json.loads,(dataset/batch/'registry.jsonl').read_bytes().splitlines())}
    tasks = [(r,regs[r['record_id']],cache[r['record_id']]['Pressure']) for r in selected[:args.limit]]
    (HERE/'private').mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        results=[]
        for record in pool.map(audit,tasks):
            results.append(record)
            if len(results)%25==0: print(len(results),'nights',flush=True)
    out = {k:dict(sum((Counter(r[k]) for r in results),Counter())) for k in results[0]}
    # Keep zero categories, including any failed reader or clock check (which would abort).
    for group in out:
        for r in results:
            for key in r[group]:
                out[group].setdefault(key,0)
    out['definition'] = 'All time metrics are pooled source-RML manual sleep seconds unless labeled otherwise; same paired roster, pressure view.'
    s=out['stats']
    out['frozen_ratio']=s['frozen_context80_joint_sleep']/s['source_manual_sleep']
    if len(results)==249:
        previous=load(MANUAL/'v3_results.json')['groups']['previous_paired_fixed']['Pressure']['coverage']['sleep_retained']
        assert np.isclose(previous,out['frozen_ratio'],rtol=0,atol=1e-14)
        commit(HERE/'aggregate.json',out)
    elif args.stratified and len(results)==10:
        out['selection']='First source identifier in each prespecified 0-<25%, 25-<50%, 50-<75%, 75-100% frozen pressure coverage band for the 243-night adapter, plus all six nights from three minority adapters. Deterministic diagnostic sample; not population-weighted.'
        out['adapter_counts']=dict(Counter(r['source_reference'] for r in selected))
        out['coverage_bands']=dict(Counter(str(band(r)) for r in selected))
        out['per_band_comparison']={}
        for b in range(4):
            group=[v['stats'] for r,v in zip(selected,results) if band(r)==b]
            out['per_band_comparison'][str(b)]=dict(n=len(group),source_s=sum(v['source_manual_sleep'] for v in group),frozen_s=sum(v['frozen_context80_joint_sleep'] for v in group),tolerate_pressure_rails_under_1s_s=sum(v['short_pressure_rail_tolerance_sensitivity_sleep'] for v in group))
        commit(HERE/'raw_stratified.json',out)
    print('n',len(results),'coverage',out['frozen_ratio'],flush=True)


if __name__=='__main__':
    main()

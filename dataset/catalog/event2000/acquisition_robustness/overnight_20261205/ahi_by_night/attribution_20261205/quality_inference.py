"""Evaluate the predeclared short-pressure-rail policy with frozen normalization.

Runs on the authorized source host. All record identifiers and probabilities stay
in private output; summarize_quality.py exports only aggregate results.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

B = Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')
ROOT = B/'ahi_attribution_20261205'
sys.path[:0] = [str(B/'ahi_manual_20261205'), str(B/'ahi_external_20261205'), str(B/'reference_code/dataset')]
from diagnostics import WindowScores, diagnose_scores, THRESHOLD
from experiment_ready.additional_v1.build_sources import normalization
from experiment_ready.common import strict_starts


def load(p):
    return json.loads(Path(p).read_bytes())


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def atomic_json(p, value):
    temp = p.with_suffix('.pending')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    temp.replace(p)


def integrals(edges, flags, times):
    prefix = np.r_[0., np.cumsum(np.diff(edges)*flags)]
    index = np.minimum(np.searchsorted(edges, times, side='right')-1, len(flags)-1)
    assert np.all(index >= 0) and np.all(times <= edges[-1])
    return prefix[index] + (times-edges[index])*flags[index]


def exposure(cache, starts):
    left, right = starts+40, starts+50
    return tuple(integrals(cache['edges'], cache[key], right)-integrals(cache['edges'], cache[key], left)
                 for key in ('stage_known', 'stage_sleep'))


def one(model, folder, out):
    rid = folder.name
    proof = load(folder/'receipt.json')
    old_folder = Path(proof['source_native_folder'])
    assert sha(old_folder/'signal_samples32.npy') == proof['old_signal_sha256']
    assert sha(old_folder/'signal_valid32.npy') == proof['old_valid_sha256']
    for name in ('signal_samples32.npy', 'signal_valid32.npy', 'starts_frozen.npy', 'starts_short_rail.npy'):
        assert sha(folder/name) == proof['output_sha256'][name]
    old_physical = np.load(old_folder/'signal_samples32.npy', allow_pickle=False)
    old_mask = np.load(old_folder/'signal_valid32.npy', allow_pickle=False)
    physical = np.load(folder/'signal_samples32.npy', allow_pickle=False)
    mask = np.load(folder/'signal_valid32.npy', allow_pickle=False)
    assert np.array_equal(physical, old_physical, equal_nan=True), 'Policy must not change physical waveform values'
    assert np.array_equal(mask[1:], old_mask[1:]), 'Companion quality masks changed'
    assert np.all(~old_mask | mask), 'Alternative mask must retain all original valid samples'
    old_x, old_valid, norm = normalization(old_physical, old_mask)
    original_input = load(B/'overnight_20261205_0420/athens_native/run/receipts'/rid/'Pressure.exposure.json')
    assert hashlib.sha256(np.ascontiguousarray(old_x, dtype='<f4')).hexdigest() == original_input['normalized_four_channels_float32le_sha256']
    old_starts, _ = strict_starts(old_valid, old_x)
    with np.load(B/'ahi_manual_20261205/athens/private_v3'/(rid+'_Pressure.npz'), allow_pickle=False) as z:
        cache = {k: z[k] for k in z.files}
    assert bool(cache['fixed'])
    assert np.array_equal(old_starts, cache['starts'])
    assert np.array_equal(old_starts, np.load(folder/'starts_frozen.npy', allow_pickle=False))
    old_rp, old_sp = model.score(old_x, old_starts, int(cache['duration']))
    replay = diagnose_scores(old_starts, old_rp, old_sp, float(cache['duration']), cache['known_s'], cache['manual_s'],
                             cache['onsets'], float(cache['ref_tst']))
    old = diagnose_scores(old_starts, cache['resp'], cache['sleep'], float(cache['duration']), cache['known_s'], cache['manual_s'],
                          cache['onsets'], float(cache['ref_tst']))
    assert old['auto_count'] == int(cache['auto_count']) and old['auto_sleep_s'] == float(cache['auto_tst'])
    assert old['auto_all_grade'] == int(cache['auto_grade'])
    delta_old = max(float(np.max(np.abs(old_rp-cache['resp']), initial=0)),
                    float(np.max(np.abs(old_sp-cache['sleep']), initial=0)))
    means = np.asarray(norm['mean'])[:, None]
    stds = np.asarray(norm['std'])[:, None]
    x = ((physical.astype('f8')-means)/stds).astype('f4')
    x[1] = np.clip(physical[1].astype('f8')/100, 0, 1).astype('f4')
    x[~mask] = np.nan
    assert np.array_equal(x[old_mask], old_x[old_mask]), 'Original normalized valid samples changed'
    valid = (mask.all(axis=0) & np.isfinite(x).all(axis=0)).reshape(-1, 32).all(axis=1)
    starts, _ = strict_starts(valid, x)
    assert np.array_equal(starts, np.load(folder/'starts_short_rail.npy', allow_pickle=False))
    where = np.searchsorted(starts, old_starts)
    assert np.array_equal(starts[where], old_starts)
    added = np.ones(len(starts), bool)
    added[where] = False
    # Preserve every original score. Only the new contexts are new model inputs,
    # so batch-dependent BF16 arithmetic cannot perturb the original predictions.
    new_rp, new_sp = model.score(x, starts[added], int(cache['duration']))
    rp, sp = np.empty(len(starts), 'f4'), np.empty(len(starts), 'f4')
    rp[where], sp[where] = cache['resp'], cache['sleep']
    rp[added], sp[added] = new_rp, new_sp
    ks, ms = exposure(cache, starts)
    alt = diagnose_scores(starts, rp, sp, float(cache['duration']), ks, ms, cache['onsets'], float(cache['ref_tst']))
    joint_delta = np.abs(rp[where]-cache['resp'])
    sleep_delta = np.abs(sp[where]-cache['sleep'])
    assert joint_delta.max(initial=0) == 0 and sleep_delta.max(initial=0) == 0
    prediction = out/(rid+'.npz')
    np.savez_compressed(prediction, starts=starts, resp=rp, sleep=sp, known_s=ks, manual_s=ms,
                        original_starts=old_starts, original_resp=cache['resp'], original_sleep=cache['sleep'],
                        original_mean=np.asarray(norm['mean']), original_std=np.asarray(norm['std']))
    result = dict(record_id=rid, original=old, alternative=alt, original_replay_max_probability_difference=delta_old,
                  original_contexts=len(old_starts), alternative_contexts=len(starts), added_contexts=int(added.sum()),
                  independent_original_replay=replay,
                  replay_event_count_identical=replay['auto_count']==old['auto_count'],
                  replay_sleep_seconds_identical=replay['auto_sleep_s']==old['auto_sleep_s'],
                  replay_grade_identical=replay['auto_all_grade']==old['auto_all_grade'],
                  replay_respiratory_decisions_changed=int(np.sum((old_rp>=THRESHOLD)!=(cache['resp']>=THRESHOLD))),
                  replay_sleep_decisions_changed=int(np.sum((old_sp>=0.5)!=(cache['sleep']>=0.5))),
                  common_probability_max_abs_difference=float(joint_delta.max(initial=0)),
                  common_sleep_probability_max_abs_difference=float(sleep_delta.max(initial=0)),
                  common_respiratory_decisions_changed=int(np.sum((rp[where]>=THRESHOLD)!=(cache['resp']>=THRESHOLD))),
                  common_sleep_decisions_changed=int(np.sum((sp[where]>=0.5)!=(cache['sleep']>=0.5))),
                  added_exact_manual_sleep_s=float(ms[added & (ks>=10-1e-6)].sum()),
                  input_receipt_sha256=sha(folder/'receipt.json'), prediction_sha256=sha(prediction),
                  normalization=norm, completed_utc=datetime.now(timezone.utc).isoformat())
    atomic_json(out/(rid+'.json'), result)
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--device', default='cuda:0')
    p.add_argument('--limit', type=int)
    p.add_argument('--manifest', type=Path)
    p.add_argument('--watch-fixed-roster', action='store_true')
    p.add_argument('--stop-utc', default='2026-12-05T12:20:00+00:00')
    a = p.parse_args()
    inp = ROOT/'quality_sensitivity/private'
    out = ROOT/'quality_sensitivity/predictions_private'
    out.mkdir(parents=True, exist_ok=True)
    if a.watch_fixed_roster:
        prior = load(B/'ahi_manual_20261205/athens/v3_outputs.private.json')
        folders = [inp/rid for rid, views in sorted(prior.items()) if all(views[m]['fixed'] for m in ('Pressure', 'Thermistor'))]
        assert len(folders) == 249
    elif a.manifest:
        manifest = load(a.manifest)
        folders = [Path(r['directory']) for r in manifest['records']]
        for r, folder in zip(manifest['records'], folders):
            assert folder.name == r['record_id'] and sha(folder/'receipt.json') == r['receipt_sha256']
    else:
        folders = sorted(p.parent for p in inp.glob('*/receipt.json'))
    if a.limit is not None:
        folders = folders[:a.limit]
    if not folders:
        raise ValueError('No verified sensitivity inputs ready')
    model = WindowScores(device=a.device)
    atomic_json(out.parent/'inference_identity.json', dict(script_sha256=sha(__file__),
                policy_sha256=sha(ROOT/'protocol.json'), threshold=THRESHOLD,
                model='TimeBase H64 frozen respiratory and sleep', normalization='original per-night parameters',
                manifest_sha256=sha(a.manifest) if a.manifest else None,
                started_utc=datetime.now(timezone.utc).isoformat()))
    while True:
        done = 0
        for folder in folders:
            finished = out/(folder.name+'.json')
            if finished.exists():
                result = load(finished)
                assert result['input_receipt_sha256'] == sha(folder/'receipt.json')
                assert result['prediction_sha256'] == sha(out/(folder.name+'.npz'))
                done += 1
                continue
            if not (folder/'receipt.json').exists():
                continue
            row = one(model, folder, out)
            done += 1
            print(json.dumps({'completed_in_pass': done, 'roster': len(folders), 'added_contexts': row['added_contexts']}), flush=True)
        atomic_json(out.parent/'inference_progress.json', dict(completed=done, expected=len(folders),
                    updated_utc=datetime.now(timezone.utc).isoformat()))
        if done == len(folders):
            print(json.dumps({'status': 'COMPLETE_FIXED_ROSTER' if a.watch_fixed_roster else 'COMPLETE_AVAILABLE_INPUTS', 'inputs': done}), flush=True)
            break
        if not a.watch_fixed_roster or datetime.now(timezone.utc) >= datetime.fromisoformat(a.stop_utc):
            print(json.dumps({'status': 'INCOMPLETE_INPUTS', 'completed': done, 'expected': len(folders)}), flush=True)
            break
        time.sleep(5)


if __name__ == '__main__':
    main()

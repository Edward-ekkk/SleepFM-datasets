"""Read published Dräger EIT exports without rewriting clocks or signal values.

Layout evidence: EIT-ALIVE/eitprocessing draeger.py, Git blob
5fb048fd8367c45a74c39a4116bddba909095954 (Apache-2.0).
This independent decoder preserves fields that the upstream loader discards.
EIT pixels and device extrema are not PSG channels or manual respiratory labels.
"""
from pathlib import Path
import numpy as np


def frame_dtype(medibus_count):
    if medibus_count not in (52, 58):
        raise ValueError('Only the documented 52/58-field layouts are supported')
    return np.dtype([
        ('fraction_day', '<f8'), ('unnamed', '<f4'),
        ('pixels', '<f4', (32, 32)), ('min_max_flag', '<i4'),
        ('event_marker', '<i4'), ('event_text_raw', 'V30'),
        ('timing_error', '<i4'), ('medibus', '<f4', (medibus_count,)),
    ], align=False)


def read_draeger_eit(path):
    """Return original arrays and a separate sentinel validity mask; never unwrap.

    Headerless little-endian layout must be uniquely identifiable by file size.
    Source metadata must establish whether any Medibus signal belongs to the
    measured person. In Zenodo17423608 pressure-pod signals explicitly do not.
    """
    path = Path(path)
    layouts = [(n, frame_dtype(n)) for n in (52, 58)]
    candidates = [(n, d) for n, d in layouts
                  if path.stat().st_size > 0 and path.stat().st_size % d.itemsize == 0]
    if len(candidates) != 1:
        raise ValueError('Empty, truncated, unsupported or ambiguous file layout')
    n, dtype = candidates[0]
    frames = np.fromfile(path, dtype=dtype)
    time = frames['fraction_day'] * 86400
    medibus = frames['medibus']
    return {
        'frames': frames, 'frame_bytes': dtype.itemsize, 'medibus_fields': n,
        'raw_seconds_of_day': time, 'pixel_impedance': frames['pixels'],
        'medibus_raw': medibus,
        'medibus_present_by_upstream_sentinel': np.isfinite(medibus) & (medibus >= -1e30),
        'medibus_physical_validity_confirmed': False,
        'global_impedance_derived': frames['pixels'].sum(axis=(1, 2), dtype=np.float64),
        'time_unwrapped': False, 'values_interpolated': False,
        'clinical_event_labels': None, 'PSG_four_channel_input_available': False,
    }


def diagnose_midnight_wrap(raw_seconds):
    """Offer a separate diagnostic axis only for an unambiguous midnight jump.

    A date is absent. This neither establishes absolute dates nor authorizes
    cross-device alignment; callers must retain the original time array.
    """
    raw = np.asarray(raw_seconds, dtype=np.float64)
    if raw.ndim != 1 or len(raw) < 2 or not np.isfinite(raw).all():
        return {'status': 'HOLD_INVALID_CLOCK', 'diagnostic_seconds': None}
    delta = np.diff(raw)
    wrap = np.flatnonzero(delta < -43200)
    if np.any((delta <= 0) & (delta >= -43200)):
        return {'status': 'HOLD_NON_MIDNIGHT_REVERSAL_OR_REPEAT', 'diagnostic_seconds': None}
    if len(wrap) and (not np.all(raw[wrap] > 86340) or not np.all(raw[wrap + 1] < 60)):
        return {'status': 'HOLD_WRAP_NOT_AT_MIDNIGHT', 'diagnostic_seconds': None}
    offset = np.r_[0, np.cumsum(delta < -43200)] * 86400
    adjusted = raw + offset
    if not np.all(np.diff(adjusted) > 0):
        return {'status': 'HOLD_UNRESOLVED_CLOCK', 'diagnostic_seconds': None}
    return {'status': 'MIDNIGHT_DIAGNOSTIC' if len(wrap) else 'ALREADY_MONOTONIC',
            'wrap_after_indices': wrap.tolist(), 'diagnostic_seconds': adjusted}

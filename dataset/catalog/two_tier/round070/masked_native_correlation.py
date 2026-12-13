"""Two-channel correlations on jointly observed native samples at a fixed lag."""

from itertools import combinations

import numpy as np


CANDIDATE_CORRELATION = 0.95
STRONG_CORRELATION = 0.995
VARIATION_FLOOR = 1e-12


def direct_correlations(query, reference, lag, minimum_samples):
    start = max(0, -lag)
    stop = min(query.shape[1], reference.shape[1] - lag)
    if stop <= start:
        return 0, np.full(2, np.nan)
    q = query[:, start:stop]
    r = reference[:, start + lag:stop + lag]
    mask = np.isfinite(q).all(axis=0) & np.isfinite(r).all(axis=0)
    n = int(mask.sum())
    if n < minimum_samples:
        return n, np.full(2, np.nan)
    q = q[:, mask].astype(np.float64)
    r = r[:, mask].astype(np.float64)
    q -= q.mean(axis=1, keepdims=True)
    r -= r.mean(axis=1, keepdims=True)
    q_norm = np.sqrt(np.einsum("ij,ij->i", q, q))
    r_norm = np.sqrt(np.einsum("ij,ij->i", r, r))
    norms = (q_norm > np.sqrt(n) * VARIATION_FLOOR) & (r_norm > np.sqrt(n) * VARIATION_FLOOR)
    scores = np.full(2, np.nan)
    scores[norms] = np.einsum("ij,ij->i", q[norms], r[norms]) / (q_norm[norms] * r_norm[norms])
    return n, scores


def workspace_features(values, keep):
    if not np.any(keep):
        return np.zeros_like(values, dtype=np.float64)
    values = np.asarray(values, dtype=np.float64)
    centered = values - values[:, keep].mean(axis=1, keepdims=True)
    return np.where(keep, centered, 0.0)


def masked_pair_correlations(query, reference, shifts, minimum_samples):
    assert query.shape[0] == reference.shape[0] == 2
    size = 1 << (query.shape[1] + reference.shape[1] - 2).bit_length()
    q_mask = np.isfinite(query).all(axis=0)
    r_mask = np.isfinite(reference).all(axis=0)
    q = workspace_features(query, q_mask)
    r = workspace_features(reference, r_mask)
    iq = np.fft.rfft(q_mask, n=size)
    ir = np.fft.rfft(r_mask, n=size)
    inside = (shifts > -query.shape[1]) & (shifts < reference.shape[1])
    bins = shifts[inside] % size

    def sum_at_shifts(ref_fft, query_fft, selected):
        return np.fft.irfft(ref_fft * query_fft.conjugate(), n=size)[selected]

    n_float = sum_at_shifts(ir, iq, bins)
    n_rounded = np.rint(n_float)
    assert np.max(np.abs(n_float - n_rounded), initial=0.0) < 1e-4
    assert np.all((0 <= n_rounded) & (n_rounded <= min(q_mask.sum(), r_mask.sum())))
    counts = np.zeros(len(shifts), dtype=np.int32)
    counts[inside] = n_rounded.astype(np.int32)
    good = counts >= minimum_samples
    scores = np.full((2, len(shifts)), np.nan)
    if not np.any(good):
        return counts, scores, 0

    selected = shifts[good] % size
    n = counts[good]
    retry = np.zeros(len(n), dtype=bool)
    for lead in range(2):
        qs = np.fft.rfft(q[lead], n=size)
        rs = np.fft.rfft(r[lead], n=size)
        q_total = sum_at_shifts(ir, qs, selected)
        r_total = sum_at_shifts(rs, iq, selected)
        q2 = sum_at_shifts(ir, np.fft.rfft(q[lead] ** 2, n=size), selected)
        r2 = sum_at_shifts(np.fft.rfft(r[lead] ** 2, n=size), iq, selected)
        cross = sum_at_shifts(rs, qs, selected)
        q_ss = q2 - q_total ** 2 / n
        r_ss = r2 - r_total ** 2 / n
        q_err = np.finfo(float).eps * 128 * max(1.0, np.dot(q[lead], q[lead]))
        r_err = np.finfo(float).eps * 128 * max(1.0, np.dot(r[lead], r[lead]))
        stable = (q_ss > np.maximum(q_err, n * VARIATION_FLOOR ** 2)) & (
            r_ss > np.maximum(r_err, n * VARIATION_FLOOR ** 2)
        )
        possible = np.full(len(n), np.nan)
        possible[stable] = (cross - q_total * r_total / n)[stable] / np.sqrt(q_ss[stable] * r_ss[stable])
        unstable = (~stable) | (np.abs(possible) > 1 + 1e-8)
        unstable |= (np.abs(possible - CANDIDATE_CORRELATION) < 1e-6) | (
            np.abs(possible - STRONG_CORRELATION) < 1e-6
        )
        retry |= unstable
        scores[lead, good] = possible

    for i in np.flatnonzero(good)[retry]:
        expected_count, validated = direct_correlations(query, reference, int(shifts[i]), minimum_samples)
        assert expected_count == counts[i]
        scores[:, i] = validated
    return counts, scores, int(retry.sum())


def classify_lags(query, reference, shifts, respiratory_leads, minimum_samples):
    status = np.zeros(len(shifts), dtype=np.int8)
    audit_checks = 0
    direct_retries = 0
    largest_r = -1.0
    for lead_pair in combinations(respiratory_leads, 2):
        pair = list(lead_pair)
        q, r = query[pair], reference[pair]
        counts, coeff, retries = masked_pair_correlations(q, r, shifts, minimum_samples)
        direct_retries += retries
        eligible = np.isfinite(coeff).all(axis=0)
        valid_indices = np.flatnonzero(eligible)
        if not len(valid_indices):
            continue
        maxima = coeff[:, eligible].max(axis=0)
        minima = coeff[:, eligible].min(axis=0)
        checks = {valid_indices[0], valid_indices[-1], valid_indices[len(valid_indices) // 2],
                  valid_indices[maxima.argmax()], valid_indices[minima.argmax()]}
        for idx in checks:
            n, direct = direct_correlations(q, r, int(shifts[idx]), minimum_samples)
            assert n == counts[idx]
            assert np.allclose(direct, coeff[:, idx], rtol=0.0, atol=2e-7)
            audit_checks += 1
        classes = np.ones(len(valid_indices), dtype=np.int8)
        classes[maxima >= CANDIDATE_CORRELATION] = 2
        classes[minima > STRONG_CORRELATION] = 3
        status[eligible] = np.maximum(status[eligible], classes)
        largest_r = max(largest_r, float(maxima.max()))
    return status, audit_checks, direct_retries, largest_r


def synthetic_controls():
    rng = np.random.default_rng(270)
    width = 19_200
    query = rng.normal(size=(3, 45_000))
    reference = np.full((3, 45_077), np.nan)
    actual_shift = 51
    reference[:, actual_shift:actual_shift + query.shape[1]] = query * 2.3 + 27.0
    for start in range(7000, 43_000, 6600):
        query[:, start:start+551] = np.nan
        reference[:, start+2250:start+3002] = np.nan
    shifts = np.arange(actual_shift - 13, actual_shift + 14)
    result, checks, _, _ = classify_lags(query, reference, shifts, range(3), width)
    assert np.flatnonzero(result == 3).tolist() == [13]
    assert np.count_nonzero(result == 1) == len(shifts) - 1
    for data in (query, reference):
        gaps = np.flatnonzero(~np.isfinite(data).all(axis=0))
        assert (np.max(np.diff(np.r_[-1, gaps, data.shape[1]])) - 1) < width

    negative = rng.normal(size=(3, 45_077))
    negative[:, 100:10_000] = np.nan
    result, audited, _, _ = classify_lags(query, negative, shifts, range(3), width)
    assert np.all(result == 1)
    checks += audited

    unsupported = reference.copy()
    unsupported[[0, 2]] = np.nan
    result, _, _, _ = classify_lags(query, unsupported, shifts, range(3), width)
    assert np.all(result == 0)

    threshold_q = rng.normal(size=(2, 4600))
    threshold_aux = rng.normal(size=(2, 4600))
    threshold_q -= threshold_q.mean(axis=1, keepdims=True)
    threshold_aux -= threshold_aux.mean(axis=1, keepdims=True)
    q_norm = np.sqrt(np.einsum("ij,ij->i", threshold_q, threshold_q))
    q_unit = threshold_q / q_norm[:, None]
    threshold_aux -= np.einsum("ij,ij->i", threshold_aux, q_unit)[:, None] * q_unit
    aux_unit = threshold_aux / np.sqrt(np.einsum("ij,ij->i", threshold_aux, threshold_aux))[:, None]
    for target in (0.95-5e-8, 0.95+5e-8, 0.995-5e-8, 0.995+5e-8):
        threshold_r = target*q_unit + np.sqrt(1.0-target**2)*aux_unit
        _, observed, retries = masked_pair_correlations(threshold_q, threshold_r, np.array([0]), 4100)
        assert retries == 1 and np.allclose(observed[:, 0], target, atol=2e-12, rtol=0.0)
    return {"masked_shifted_copy_recovered": True, "negative_controls_separated": True,
            "insufficient_shared_leads_remain_unresolved": True, "near_threshold_direct_cases": 4,
            "synthetic_direct_checks": checks}

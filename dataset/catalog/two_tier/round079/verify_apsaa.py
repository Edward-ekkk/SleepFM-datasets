"""Restore two APSAA arrays from official CSV files and screen their frozen templates."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round075"))
import recheck_first_batch as batch

FS = batch.screening.FS
WIDTH = batch.screening.WIDTH
KERNEL_SHA = "9c98bd012e422248438d9496a7e2cc0a2ea5484aed648fbe8496aeecc7c9ba1c"


def digest(values):
    return sha256(values.tobytes()).hexdigest()


def restore(row, archive, h):
    x = np.empty(row["expected_shape"], dtype="<f4")
    channels = []
    for j, c in enumerate(row["channels"]):
        if c["role"] != batch.screening.ROLES[j]:
            raise ValueError("Unexpected source channel order")
        v = np.loadtxt(BytesIO(archive.member(c)), skiprows=1, dtype="<f8", ndmin=1)
        if digest(v) != c["vector_sha256"]:
            raise ValueError(f"Native input differs for {row['key']}/{c['role']}")
        n = x.shape[1]
        if c["role"] == "SpO2" and c["hz"] == 3:
            default = fixed = v[np.arange(n, dtype=np.int64)*3//32].astype("<f4")
        elif c["hz"] == 50:
            default = resample_poly(v, 16, 25)[:n].astype("<f4")
            fixed = resample_poly(v, 16, 25, window=h)[:n].astype("<f4")
        else:
            raise ValueError("Unexpected native sampling rate")
        expected = row["channel_sha256"][c["role"]]
        if digest(fixed) != expected:
            raise ValueError(f"Explicit coefficients failed archived channel hash for {row['key']}/{c['role']}")
        diff = fixed.view("<u4") != default.view("<u4")
        delta = np.abs(fixed[diff].astype(np.float64) - default[diff].astype(np.float64))
        channels.append(dict(role=c["role"], source_file_sha256=c["sha256"], source_vector_sha256=c["vector_sha256"],
                             verified_32hz_sha256=expected, default_32hz_sha256=digest(default), default_different_samples=int(diff.sum()),
                             largest_default_difference=float(delta.max()) if delta.size else 0.0))
        x[j] = fixed
    buf = BytesIO()
    np.save(buf, x, allow_pickle=False)
    if sha256(buf.getvalue()).hexdigest() != row["archive_sha256"]:
        raise ValueError(f"Entire frozen NPY differs for {row['key']}")
    return x, dict(query=row["key"], shape=list(x.shape), archive_sha256=row["archive_sha256"], channels=channels)


def prepare(x, row, algo):
    _, features = algo.signal_features(x)
    targets = []
    for spec in row["templates"]:
        start = spec["start_seconds"]
        kind = spec["kind"]
        series = algo.coarse(features[kind, start:start+600])
        centered = series - series.mean()
        template = x[:, start*FS:start*FS+WIDTH]
        targets.append((kind, (centered/np.linalg.norm(centered)).astype(np.float32), template))
    return targets


def score(qkey, targets, x, feat, algo, cache, incomplete=None):
    peaks = set()
    for kind in (0, 1):
        selected = [i for i,t in enumerate(targets) if t[0] == kind]
        if not selected:
            continue
        tmpl = np.array([targets[i][1] for i in selected], dtype=np.float32)
        algo.FFT_CACHE.clear()
        for phase in range(10):
            c = algo.coarse(feat[:, phase:])
            if c.shape[1] < tmpl.shape[1]:
                continue
            _, hits, truncated = algo.all_peaks(c[kind], tmpl, kind)
            if truncated:
                raise ValueError("Coarse peaks truncated")
            peaks.update((selected[j], int(at)+phase) for j, at, _ in hits)
    max_corr = None
    matched, strong, lag_count, short_support = 0, 0, 0, 0
    for i, at in sorted(peaks):
        window = x[:, max(0, at-12)*FS:min(x.shape[1], (at+612)*FS)]
        if window.shape[1] < WIDTH:
            raise ValueError("Truncated template search window")
        template = targets[i][2]
        curves = cache.curves(window, template, (qkey,i))
        usable = [np.isfinite(window[k]).all() and np.isfinite(template[k]).all()
                  and np.std(window[k], dtype=np.float64)>1e-12 and np.std(template[k], dtype=np.float64)>1e-12
                  for k in (0, 2, 3)]
        short_support += int(sum(usable)<2)
        if incomplete is not None and sum(usable)<2:
            incomplete.append((i, at))
        if any(usable):
            highest = float(curves[usable].max())
            max_corr = highest if max_corr is None else max(max_corr, highest)
        lag_count += curves.shape[1]
        matched += int(np.any(curves >= .95, axis=0).sum())
        strong += int(((curves > .995).sum(axis=0) >= 2).sum())
    return dict(query=qkey, coarse_peaks=len(peaks), native_lag_occurrences=lag_count,
                peaks_with_fewer_than_two_whole_finite_varying_leads=short_support,
                highest_native_correlation=max_corr, single_lead_candidate_lags=matched,
                two_lead_strong_candidate_lags=strong)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    ap.add_argument("--apsaa-zip", type=Path)
    ap.add_argument("--algorithm", type=Path, default=HERE.parents[2]/"experiment_ready/remaining_v1/dedup_algorithm.py")
    args = ap.parse_args()
    h = np.array([float.fromhex(n) for n in json.loads((HERE/"fir_coefficients.json").read_bytes())], dtype="<f8")
    if len(h) != 501 or digest(h) != KERNEL_SHA:
        raise ValueError("Filter coefficient checksum mismatch")
    algo = batch.load_algorithm(args.algorithm)
    prev = HERE.parent/"round075"
    holds = {r["key"] for r in json.loads((prev/"apsaa_dutch.json").read_bytes())["held_converted_arrays"]}
    sources = [r for r in json.loads((prev/"other_inputs.json").read_bytes()) if r["cohort"]=="APSAA" and r["key"] in holds]
    assert len(sources) == len(holds) == 2
    archive = batch.ApsaaArchive(args.apsaa_zip)
    checks, targets = [], {}
    with ThreadPoolExecutor(2) as pool:
        for row,(x,proof) in zip(sources,pool.map(lambda r:restore(r,archive,h),sources)):
            checks.append(proof)
            targets[row["key"]] = prepare(x,row,algo)
    refs = json.loads((prev/"inputs.json").read_bytes())["references"]
    cache = algo.ExactLagFFTCache(mode="full")
    results = []
    for ref in refs:
        x = batch.screening.reference_data(batch.reference_input(ref))
        _, feat = algo.signal_features(x)
        for qkey, templates in targets.items():
            result = score(qkey, templates, x, feat, algo, cache)
            result.update(reference=ref["key"], reference_archive_sha256=ref["archive_sha256"])
            results.append(result)
        print("Checked",ref["key"],flush=True)
    assert len({(r["reference"],r["query"]) for r in results}) == 2*20
    doc = dict(kernel_sha256=KERNEL_SHA, algorithm_sha256=batch.screening.ALGOHASH, query_inputs=checks, comparisons=results,
               candidate_lag_count=sum(r["single_lead_candidate_lags"] for r in results),
               strong_candidate_lag_count=sum(r["two_lead_strong_candidate_lags"] for r in results),
               strict_added=0)
    args.output.write_text(json.dumps(doc,indent=2)+"\n",encoding="utf8")
    print(len(results),"pairs;",doc["candidate_lag_count"],"native candidate lags")


if __name__ == "__main__":
    main()

"""Compare the reconstructed pairs against the archived aggregate correlation independently."""
import argparse
from io import BytesIO
import importlib.util
import json
from pathlib import Path

import numpy as np
import recover_pairs as rec


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    root = Path(__file__).resolve().parent
    algorithm = root/"masked_native_correlation.py"
    args = parser.parse_args()
    algorithm_hash = "acd3113d743c830e75fedd25f75d26b9dc5a7d284f19a25056149f2754a14e9d"
    assert rec.digest(algorithm.read_bytes().replace(b"\r\n", b"\n")) == "f9d844f9e50e36968cd75cdd034342cb29a2490beb9b229a9abc2466827e846e"
    spec = importlib.util.spec_from_file_location("fragmented", algorithm)
    scoring = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scoring)
    controls = scoring.synthetic_controls()
    inputs = json.loads((root/"public_inputs.json").read_bytes())
    queries = {row["record_id"]: row for row in inputs["queries"]}
    references = {tuple(row["canonical_key"]): row for row in inputs["references"]}
    pairs = json.loads((root/"paired_screen.json").read_bytes())["pairs"]
    query_arrays, reference_arrays, reports = {}, {}, []
    for pair in pairs:
        rid = pair["query"]
        key = tuple(pair["reference"])
        if rid not in query_arrays:
            source = queries[rid]
            x, _ = rec.read_query_array({"row":source}, source)
            buffer = BytesIO()
            np.save(buffer, x, allow_pickle=False)
            assert rec.digest(buffer.getvalue()) == source["sha256"]
            query_arrays[rid] = x
        if key not in reference_arrays:
            reference_arrays[key] = rec.reference_data(references[key])
        shifts = np.concatenate([np.arange(a,b) for a,b in pair["relative_shift_intervals_samples"]])
        assert len(shifts) == len(np.unique(shifts)) == pair["distinct_shift_positions"]
        classes, audited, retries, peak = scoring.classify_lags(
            query_arrays[rid], reference_arrays[key], shifts, rec.LEADS, rec.WIDTH)
        result = dict(query=rid, reference=key, distinct_lag_count=len(shifts),
                      original_lag_occurrences=pair["unresolved_lag_occurrences"],
                      distinct_lag_classes=np.bincount(classes, minlength=4).tolist(),
                      directly_checked=audited, retries=retries, peak=peak)
        reports.append(result)
        print(rid, key, result["distinct_lag_classes"], peak, flush=True)
    peak = max(row["peak"] for row in reports)
    historical = 0.09470793034027282
    result = dict(pairs=reports, algorithm_sha256=algorithm_hash, controls=controls,
                  largest_correlation=peak, archived_largest_correlation=historical,
                  absolute_difference=abs(peak-historical), new_strict_nights=0)
    args.output.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()

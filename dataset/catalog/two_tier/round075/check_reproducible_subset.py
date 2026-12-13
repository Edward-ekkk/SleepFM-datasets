"""Audit all matching inputs, explicitly holding records with byte-different conversions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import recheck_first_batch as batch


def run(args):
    args.feature_cache.mkdir(parents=True, exist_ok=True)
    algorithm = batch.load_algorithm(args.algorithm)
    archive = batch.ApsaaArchive(args.apsaa_zip) if args.cohort == "APSAA" else None
    inputs = json.loads((batch.HERE / "inputs.json").read_bytes())
    registered = json.loads((batch.HERE / "other_inputs.json").read_bytes())
    sources = [s for s in registered if s["cohort"] == args.cohort]

    def inspect(source):
        try:
            batch.checked_features(source, algorithm, archive, args.feature_cache)
        except ValueError as exc:
            expected = f"Reconstructed four-channel array for {source['key']} differs from archived input"
            if str(exc) != expected:
                raise
            return dict(key=source["key"], reason=str(exc))
        return None

    with ThreadPoolExecutor(3) as pool:
        holds = [result for result in pool.map(inspect, sources) if result]
    excluded = {row["key"] for row in holds}
    inputs["queries"] = [s for s in sources if s["key"] not in excluded]
    if not inputs["queries"]:
        raise ValueError("No verified query inputs")
    result = batch.compare(inputs, algorithm, archive, args.feature_cache)
    result.update(registered_queries=len(sources), held_converted_arrays=holds)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print("Compared", result["compared_pairs"], "pairs. Queries retained / held:", result["queries"], len(holds))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cohort", choices=("APSAA", "PHYSIONET_2018"), required=True)
    parser.add_argument("--feature-cache", type=Path, required=True)
    parser.add_argument("--algorithm", type=Path, default=batch.HERE.parents[2]/"experiment_ready/remaining_v1/dedup_algorithm.py")
    parser.add_argument("--apsaa-zip", type=Path)
    run(parser.parse_args())

"""Reproduce the five published prediction hashes and save only private score vectors."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def run(args):
    results = json.loads(args.previous.read_bytes())
    audit = json.loads(args.audit.read_bytes())
    assert sha(args.reader) == results["frozen_runtime_sha256"]
    spec = importlib.util.spec_from_file_location("model_runtime", args.reader)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    assert runtime.THRESHOLD == results["cutoff"] and runtime.CHECKPOINT == results["checkpoint_sha256"]
    predict = runtime.init_frozen(args.model)
    arrays = {}
    indexed = {r["record_key"]: r for r in results["records"]}
    for item in audit["records"]:
        key, rid = item["record_key"], item["record_id"]
        previous = indexed[key]
        assert previous["status"] == "scored"
        labels_file = args.inputs / (rid + ".labels.npz")
        signal_file = args.inputs / (rid + ".npz")
        assert sha(labels_file) == item["private_label_package_sha256"] and sha(signal_file) == item["normalized_signal_sha256"]
        with np.load(labels_file, allow_pickle=False) as lab, np.load(signal_file, allow_pickle=False) as data:
            starts, x = lab["starts"], data["x"]
            parts = []
            for begin in range(0, len(starts), 64):
                batch = np.stack([x[:, s * 32:(s + 80) * 32] for s in starts[begin:begin + 64]])
                assert np.isfinite(batch).all()
                parts.append(predict(batch))
        scores = np.concatenate(parts)
        assert scores.shape == starts.shape and scores.dtype == np.float32
        assert hashlib.sha256(scores.astype("<f4", copy=False).tobytes()).hexdigest() == previous["all_strict_probabilities_float32le_sha256"]
        arrays[rid] = scores
    assert len(arrays) == len(indexed) == 5
    np.savez(args.output, **arrays)
    print("Five original per-night score hashes reproduced.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "audit", "inputs", "model", "reader", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    run(parser.parse_args())

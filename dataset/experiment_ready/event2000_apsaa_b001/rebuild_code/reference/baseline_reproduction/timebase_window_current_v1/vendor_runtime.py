"""Shared, hospital-binary-only experiment utilities. Private artifacts stay here."""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import time
import uuid
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import average_precision_score, roc_auc_score
from torch import nn
from torch.nn import functional as F

WORKSPACE = Path(__file__).resolve().parent
PROJECT = WORKSPACE.parent
DATA_DIR = PROJECT / "data/hospital/hdf5/hospital_all_continuous_source_labels"
CACHE_DIR = PROJECT / "data/timebase_binary_cache"
RESULTS_DIR = PROJECT / "results_timebase"
PROTOCOL = {"dataset": "hospital", "task": "binary", "channels": ["Flow", "SpO2", "Effort"],
            "sampling_rate": 32, "input_seconds": 80, "target_seconds": [40, 50],
            "stride_seconds": 10, "label_rule": "longest_contiguous_nonzero_ge_5_seconds",
            "quality_rule": "all_input_samples_valid_and_finite", "split": [0.4, 0.2, 0.4]}


def valid_run(value):
    if not isinstance(value, str) or re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value) is None:
        raise ValueError("Invalid run name")
    return value


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".pending")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)


def status(run, phase, **values):
    message = {"run": valid_run(run), "phase": phase, "updated_unix": time.time(), **values}
    atomic_json(WORKSPACE / ("status_" + run + ".json"), message)
    print(json.dumps(message, allow_nan=False), flush=True)


def set_seed(seed, threads=4):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(threads)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True


def source_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(WORKSPACE.glob("*.py"))}


def class_weights(labels):
    counts = np.bincount(np.asarray(labels, dtype=np.int64), minlength=2)
    if np.any(counts == 0):
        raise ValueError("Both training classes are required")
    weights = 1.0 / np.sqrt(counts.astype(np.float64))
    weights /= weights.mean()
    return torch.tensor(weights, dtype=torch.float32), counts.tolist()


class BinaryFocalLoss(nn.Module):
    def __init__(self, weights, gamma=2.0):
        super().__init__()
        self.register_buffer("weights", weights)
        self.gamma = float(gamma)

    def forward(self, logits, labels):
        ce = F.cross_entropy(logits.float(), labels, reduction="none")
        return (self.weights[labels] * (1 - torch.exp(-ce)).pow(self.gamma) * ce).mean()


def metrics(labels, probabilities, threshold=0.5):
    y = np.asarray(labels, dtype=np.int64)
    p = np.asarray(probabilities, dtype=np.float64)
    if y.ndim != 1 or p.shape != y.shape or not len(y) or not np.isfinite(p).all():
        raise ValueError("Invalid binary evaluation arrays")
    pred = p >= threshold
    tp = int(np.sum(pred & (y == 1))); fp = int(np.sum(pred & (y == 0)))
    fn = int(np.sum(~pred & (y == 1))); tn = int(np.sum(~pred & (y == 0)))
    ratio = lambda a, b: float(a / b) if b else 0.0
    f1 = ratio(2 * tp, 2 * tp + fp + fn)
    f0 = ratio(2 * tn, 2 * tn + fp + fn)
    both = len(np.unique(y)) == 2
    return {"windows": len(y), "positive_windows": int(y.sum()), "threshold": float(threshold),
            "accuracy": ratio(tp + tn, len(y)), "macro_f1": (f1 + f0) / 2,
            "event_f1": f1, "precision": ratio(tp, tp + fp),
            "sensitivity": ratio(tp, tp + fn), "specificity": ratio(tn, tn + fp),
            "balanced_accuracy": (ratio(tp, tp + fn) + ratio(tn, tn + fp)) / 2,
            "auroc": float(roc_auc_score(y, p)) if both else None,
            "auprc": float(average_precision_score(y, p)) if both else None,
            "brier": float(np.mean((p - y) ** 2)), "tn": tn, "fp": fp, "fn": fn, "tp": tp}


def select_threshold(labels, probabilities):
    """Exact validation macro-F1 selection, grouping tied scores together."""
    y = np.asarray(labels, dtype=np.int64)
    p = np.asarray(probabilities, dtype=np.float64)
    order = np.argsort(-p, kind="stable")
    scores, truth = p[order], y[order]
    end = np.r_[np.flatnonzero(scores[:-1] != scores[1:]), len(scores) - 1]
    tp = np.cumsum(truth)[end].astype(float)
    fp = (end + 1) - tp
    fn = y.sum() - tp; tn = (len(y) - y.sum()) - fp
    f1 = np.divide(2 * tp, 2 * tp + fp + fn, out=np.zeros_like(tp), where=2 * tp + fp + fn > 0)
    f0 = np.divide(2 * tn, 2 * tn + fp + fn, out=np.zeros_like(tn), where=2 * tn + fp + fn > 0)
    values = (f1 + f0) / 2
    best = np.flatnonzero(np.isclose(values, values.max(), rtol=0, atol=1e-12))
    chosen = best[np.argmin(np.abs(scores[end[best]] - 0.5))]
    threshold = float(scores[end[chosen]])
    # All-negative endpoint can be optimal for degenerate validation sets.
    endpoint = metrics(y, p, float(np.nextafter(p.max(), np.inf)))
    chosen_metrics = metrics(y, p, threshold)
    if endpoint["macro_f1"] > chosen_metrics["macro_f1"]:
        return endpoint["threshold"], endpoint
    return threshold, chosen_metrics


def normalized(x, mean, std):
    return (x - mean) / std


def input_channel_indices(config):
    """Legacy configs use all channels; selection preserves [batch, channels, time]."""
    names = config.get("channels", PROTOCOL["channels"])
    if not isinstance(names, list) or not names or len(set(names)) != len(names):
        raise ValueError("Expected distinct input channel names")
    if any(name not in PROTOCOL["channels"] for name in names):
        raise ValueError("Unsupported input channel")
    if int(config.get("model", {}).get("input_channels", 3)) != len(names):
        raise ValueError("Model input channels differ from selected channels")
    return tuple(PROTOCOL["channels"].index(name) for name in names)


def select_input_channels(x, channel_indices=None):
    # Always normalize all three measured channels before this selection. The dataset
    # retains the same three-channel quality/finite mask for every comparison.
    if x.ndim != 3 or x.shape[1] != 3:
        raise ValueError("Expected the common three-channel hospital input")
    if channel_indices is None or tuple(channel_indices) == (0, 1, 2):
        return x
    return x[:, list(channel_indices), :]


@torch.inference_mode()
def predict(model, loader, device, mean, std, channel_indices=None):
    model.eval()
    ys, ps = [], []
    for x, y in loader:
        x = normalized(x.to(device, non_blocking=True), mean, std)
        x = select_input_channels(x, channel_indices)
        prob = model(x)["main_logits"].float().softmax(-1)[:, 1]
        ys.append(y.numpy()); ps.append(prob.cpu().numpy())
    if not ys:
        raise ValueError("Evaluation split has no valid windows")
    return np.concatenate(ys), np.concatenate(ps)


def load_checkpoint(path, device):
    # This is only our locally-created, server-private checkpoint.
    return torch.load(path, map_location=device, weights_only=False)


def loader_kwargs(config, training=False):
    workers = int(config.get("workers", 4))
    result = {"batch_size": int(config.get("batch_size", 256)), "num_workers": workers,
              "pin_memory": True, "drop_last": False}
    if workers:
        result.update(persistent_workers=True, prefetch_factor=2)
    if training:
        result.update(shuffle=True, generator=torch.Generator().manual_seed(int(config.get("seed", 42))))
    return result

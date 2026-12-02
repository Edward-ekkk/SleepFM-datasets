"""80/10 TimeBase inference on the full EDF clock; identical event-count AHI."""
from pathlib import Path
import numpy as np
import torch
from event_count_smallcnn.infer import binary_metrics, point_row as original_point_row, aligned
from .runtime import read, write, sha, now, guard
from .data import Bank, inference_plan, development_targets

HEADS = ('event', 'sleep', 'onset', 'offset')


def stitch(starts, probabilities, valid):
    """Only [input+40,input+50) predictions are used, once per EDF second."""
    starts = np.asarray(starts)
    valid = np.asarray(valid)
    if starts.ndim != 1 or starts.dtype.kind not in 'iu' or valid.dtype != bool:
        raise ValueError('INTEGER_STARTS_AND_BOOLEAN_GRID_REQUIRED')
    if len(set(starts.tolist())) != len(starts):
        raise ValueError('DUPLICATE_INPUT_WINDOW')
    output = {name: np.full(len(valid), np.nan, np.float32) for name in probabilities}
    written = np.zeros(len(valid), bool)
    for name, values in probabilities.items():
        if values.shape != (len(starts), 10) or not np.isfinite(values).all() or np.any((values < 0) | (values > 1)):
            raise ValueError('INVALID_DENSE_PROBABILITY:' + name)
    for i, start in enumerate(starts):
        a, b = int(start) + 40, int(start) + 50
        if a < 0 or b > len(valid) or not valid[a:b].all() or written[a:b].any():
            raise ValueError('INVALID_OR_OVERLAPPING_TARGET_GRID')
        for name, values in probabilities.items():
            output[name][a:b] = values[i]
        written[a:b] = True
    if not np.array_equal(written, valid):
        raise ValueError('VALID_SECOND_NOT_PREDICTED_EXACTLY_ONCE')
    return output


@torch.inference_mode()
def predict_record(model, row, device, bank=None, batch_size=64):
    if model.training:
        raise ValueError('MODEL_EVAL_MODE_REQUIRED')
    starts, valid = inference_plan(row)
    if not len(starts):
        return dict(record_id=row['record_id'], status='FAILED', reason='NO_VALID_80_SECOND_CONTEXT')
    bank = bank or Bank()
    arrays = {}
    for lo in range(0, len(starts), batch_size):
        guard()
        x = torch.from_numpy(bank.batch(row, starts[lo:lo+batch_size])).to(device)
        pred = model(x)
        for name in HEADS:
            logits = pred.get(name + '_logits')
            if logits is not None:
                arrays.setdefault(name, []).append(logits.float().softmax(-1)[..., 1].cpu().numpy())
    output = stitch(starts, {name: np.concatenate(parts) for name, parts in arrays.items()}, valid)
    return dict(record_id=row['record_id'], event_probability=output['event'], sleep_probability=output['sleep'],
                **{name + '_probability': output[name] for name in ('onset', 'offset') if name in output},
                valid=valid, edge_fallback=np.zeros(len(valid), bool), recording_seconds=float(row['recording_seconds']))


def point_row(row, pred, decoder, detail_path=None):
    point = original_point_row(row, pred, decoder, detail_path)
    point.update(edge_policy='Only complete 80s contexts and their central 10s targets; no padded edges',
                 observation_policy='Original EDF clock; 900s trim at both ends plus context and QC gaps remain unobserved',
                 boundary_head_used_to_split_events=False)
    return point


def choose_decoder(rows, predictions):
    aligned(rows, predictions)
    cms = np.zeros((19, 2, 2), np.int64)
    grid = np.arange(1, 20) / 20.
    for row, pred in zip(rows, predictions):
        if row['analysis_role'] != 'val_cal':
            raise ValueError('DECODER_FIT_ONLY_ON_VAL_CAL')
        if pred.get('status') == 'FAILED':
            raise ValueError('VAL_CAL_PREDICTION_FAILED_NO_POSTHOC_DROPPING')
        y = development_targets(row)['event']
        use = pred['valid'] & (y >= 0)
        for i, threshold in enumerate(grid):
            cms[i] += np.bincount(2*y[use] + (pred['event_probability'][use] >= threshold), minlength=4).reshape(2, 2)
    if (cms[0].sum(1) == 0).any():
        raise ValueError('VAL_CAL_EVENT_CLASS_MISSING')
    scores = [dict(event_threshold=float(t), **binary_metrics(cm)) for t, cm in zip(grid, cms)]
    best = max(scores, key=lambda r: (r['macro_f1'], -abs(r['event_threshold']-.5), -r['event_threshold']))
    return dict(event_threshold=best['event_threshold'], sleep_threshold=.5, minimum_duration_seconds=10,
                merge_gap_seconds=0, boundary_head_used_for_decoding=False, regression_used=False,
                fitted_on='VAL_CAL per-second known event labels only', clinical_AHI_used_for_threshold_fit=False,
                CP_used=False, grid_results=scores)


def task_metrics(rows, predictions, decoder):
    cms = {key: np.zeros((2, 2), np.int64) for key in HEADS}
    for row, pred in zip(rows, predictions):
        if pred.get('status') == 'FAILED':
            continue
        truth = development_targets(row)
        for key in HEADS:
            probability = pred.get(key + '_probability')
            if probability is None:
                continue
            mask = pred['valid'] & (truth[key] >= 0)
            threshold = decoder['event_threshold'] if key == 'event' else .5
            cms[key] += np.bincount(2*truth[key][mask] + (probability[mask] >= threshold), minlength=4).reshape(2, 2)
    return {key: binary_metrics(cm) for key, cm in cms.items() if cm.sum()}


def predict_population(model, rows, device, status_path, phase, epoch=None):
    bank, predictions = Bank(), []
    for i, row in enumerate(rows):
        guard()
        predictions.append(predict_record(model, row, device, bank))
        if i % 10 == 0 or i+1 == len(rows):
            write(status_path, dict(time=now(), phase=phase, epoch=epoch, completed=i+1, total=len(rows)))
    return predictions


def save_predictions(folder, rows, predictions, decoder):
    aligned(rows, predictions)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    points = []
    for row, pred in zip(rows, predictions):
        point = point_row(row, pred, decoder, folder / (row['record_id']+'.events.json'))
        points.append(point)
    write(folder / 'PREDICTIONS.json', dict(rows=points))
    return points

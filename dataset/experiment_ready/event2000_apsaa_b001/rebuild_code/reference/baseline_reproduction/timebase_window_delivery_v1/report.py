"""Standalone evidence report; every plotted sample remains available in NPZ."""
from __future__ import annotations
import html
import json
import math
from pathlib import Path
import numpy as np

from .common import sha

GRADES = ('Normal', 'Mild', 'Moderate', 'Severe')


def value(x, digits=3):
    if x is None:
        return 'Unavailable'
    if isinstance(x, (float, np.floating)):
        return f'{x:.{digits}f}' if math.isfinite(float(x)) else 'Unbounded'
    return html.escape(str(x))


def timeline_svg(arrays, duration, event_threshold):
    intervals = np.asarray(arrays.get('intervals', []), dtype=float).reshape(-1, 2)
    event = np.asarray(arrays.get('respiratory_probability', []), dtype=float)
    sleep = np.asarray(arrays.get('sleep_probability', []), dtype=float)
    if event.shape != (len(intervals),) or sleep.shape != event.shape:
        raise ValueError('REPORT_WINDOW_ALIGNMENT_REQUIRED')
    if not len(intervals):
        return '<p>No valid signal windows available.</p>'
    if (not np.isfinite(intervals).all() or not np.isfinite(event).all() or not np.isfinite(sleep).all()
            or np.any((event < 0) | (event > 1)) or np.any((sleep < 0) | (sleep > 1))):
        raise ValueError('REPORT_INVALID_WINDOW_PROBABILITIES')
    duration = float(duration)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('REPORT_RECORDING_DURATION_REQUIRED')
    width, left, right, top, panel = 1100, 55, 20, 35, 125
    scale = (width - left - right) / duration
    result = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 345" role="img" aria-label="Respiratory and sleep window probabilities">',
              '<rect width="1100" height="345" fill="white"/>']
    cuts = np.r_[0, np.flatnonzero(~np.isclose(intervals[1:, 0], intervals[:-1, 1], atol=1e-8, rtol=0)) + 1, len(intervals)]
    for index, (label, p, threshold, color) in enumerate((('Respiratory event probability', event, event_threshold, '#1766aa'),
                                                        ('Sleep probability', sleep, .5, '#148075'))):
        y0 = top + index * 155
        result.append(f'<text x="55" y="{y0-12}" font-size="15">{label}</text>')
        result.append(f'<rect x="{left}" y="{y0}" width="{width-left-right}" height="{panel}" fill="#edf2f6"/>')
        for start, end in zip(cuts[:-1], cuts[1:]):
            x0 = left + intervals[start, 0] * scale
            x1 = left + intervals[end-1, 1] * scale
            result.append(f'<rect x="{x0:.2f}" y="{y0}" width="{x1-x0:.2f}" height="{panel}" fill="white"/>')
            pts = ' '.join(f'{left + intervals[i].mean()*scale:.2f},{y0 + panel*(1-p[i]):.2f}' for i in range(start, end))
            result.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.1"/>')
        yt = y0 + panel * (1 - float(threshold))
        result.append(f'<line x1="{left}" x2="{width-right}" y1="{yt:.2f}" y2="{yt:.2f}" stroke="#777" stroke-dasharray="5 5"/>')
        result += [f'<text x="20" y="{y0+5}" font-size="12">1.0</text>',
                   f'<text x="20" y="{y0+panel}" font-size="12">0.0</text>']
    result.append(f'<text x="55" y="340" font-size="12">0 h</text><text x="1010" y="340" font-size="12">{duration/3600:.2f} h</text></svg>')
    return ''.join(result)


def render_html(point, arrays):
    grade = point.get('original_grade')
    title = html.escape(str(point.get('record_id', 'Patient')))
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>TimeBase patient evidence — {title}</title>',
        '<style>body{font:15px/1.6 system-ui,sans-serif;max-width:1120px;margin:32px auto;padding:0 20px;color:#17334a;background:#fff}h1{font-size:27px}h2{font-size:20px;margin-top:30px}table{border-collapse:collapse;width:100%;margin:15px 0}td,th{padding:9px 12px;border-bottom:1px solid #dce5ec;text-align:left}th{background:#e9f2fa}.muted{color:#536675}.summary{background:#edf5fb;padding:18px;border-radius:9px}code{overflow-wrap:anywhere}svg{width:100%;height:auto}</style>',
        f'<h1>TimeBase patient evidence</h1><p>Record: <b>{title}</b></p>',
        f'<p class="muted">Scope: {html.escape(str(point.get("evaluation_scope", "prediction evidence; no reference outcome used")))}</p>',
        '<div class="summary">',
        f'<b>Predicted AHI:</b> {value(point.get("predicted_ahi"))} events/hour<br>',
        f'<b>Original severity:</b> {GRADES[grade] if grade in range(4) else "Unavailable"}<br>',
        f'<b>Confidence in that severity:</b> {value(point.get("original_grade_confidence"))}<br>',
        f'<b>Research review flag:</b> {value(point.get("review_required"))}</div>',
        '<p class="muted">AHI uses approximate 10-second positive-window clusters divided by predicted sleep time on common observed coverage. Probability estimates and interval coverage have different meanings. This report describes model evidence; it does not establish medical causation.</p>',
        '<h2>Grade probabilities</h2><table><tr><th>Method</th><th>Normal</th><th>Mild</th><th>Moderate</th><th>Severe</th><th>Disagreement</th></tr>']
    for name, prediction in point.get('probability_methods', {}).items():
        probs = prediction.get('grade_probabilities') or [None] * 4
        parts.append('<tr><td>' + html.escape(name) + (' [primary]' if name == point.get('primary_probability_method') else '') +
                     '</td>' + ''.join('<td>' + value(p) + '</td>' for p in probs) + '<td>' + value(prediction.get('grade_disagreement')) + '</td></tr>')
    parts.append('</table><h2>AHI prediction intervals</h2><table><tr><th>Method</th><th>Target coverage</th><th>Lower</th><th>Upper</th><th>Candidate grades</th></tr>')
    for method, levels in point.get('prediction_intervals', {}).get('intervals', {}).items():
        for level, interval in levels.items():
            candidates = ', '.join(GRADES[i] for i in interval['candidate_severities'])
            parts.append(f'<tr><td>{html.escape(method)}</td><td>{html.escape(level)}%</td><td>{value(interval["lower"])}</td><td>{value(interval["upper"])}</td><td>{candidates}</td></tr>')
    parts.append('</table><h2>Observable evidence</h2>')
    proof = point.get('input_source_proof', {})
    if proof.get('flow_sensor_identity'):
        parts.append('<p>Flow sensor identity: ' + html.escape(proof['flow_sensor_identity']) +
                     '; legacy name ambiguous: ' + value(proof.get('flow_alias_ambiguous')) + '.</p>')
    parts.append('<table><tr><th>Group</th><th>Measurement</th><th>Value</th></tr>')
    for group, features in point.get('evidence', {}).get('groups', {}).items():
        for name, number in features.items():
            parts.append(f'<tr><td>{html.escape(group)}</td><td>{html.escape(name)}</td><td>{value(number)}</td></tr>')
    parts.append('</table><p class="muted">High subthreshold scores are possible missed-event proxies, not confirmed missed events. EEG, REM and arousal interpretations are not produced. Threshold perturbations describe sensitivity and do not change the fixed AHI decoder.</p>')
    parts.append('<h2>Window probability timeline</h2><p class="muted">Gray regions have no valid prediction. Gaps are not interpolated. Dashed lines show decision thresholds.</p>')
    parts.append(timeline_svg(arrays, point.get('recording_seconds', 1), point.get('event_threshold', .5)))
    parts.append('<h2>Review reasons</h2><ul>' + ''.join('<li>' + html.escape(s) + '</li>' for s in point.get('review_reasons', [])) + '</ul>')
    parts.append('<h2>Reproducibility</h2><p>Deployment SHA256: <code>' + html.escape(str(point.get('deployment_sha256', 'synthetic-example'))) + '</code></p>')
    parts.append('<p class="muted">Full window arrays, cluster timestamps and all numeric features accompany this report in the JSON and NPZ files.</p></html>')
    return ''.join(parts)


def write_patient_report(point, arrays, out_prefix):
    from timebase_window_current_v1.runtime import write
    prefix = Path(out_prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    json_path, npz_path, html_path = (prefix.with_suffix(s) for s in ('.json', '.npz', '.html'))
    write(json_path, point)
    np.savez_compressed(npz_path, **arrays)
    html_path.write_text(render_html(point, arrays), encoding='utf-8')
    return {kind: dict(path=str(path), sha256=sha(path))
            for kind, path in (('json', json_path), ('arrays', npz_path), ('html', html_path))}


def reliability_svg(methods):
    """Observed calibration of confidence in the unchanged original AHI grade."""
    colors = ('#1766aa', '#148075', '#b06a11', '#8054a3', '#b54861')
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 350" role="img" aria-label="Original grade reliability curves">',
           '<rect width="850" height="350" fill="white"/>',
           '<path d="M55 25 V295 H325" fill="none" stroke="#3c5263"/>',
           '<path d="M55 295 L325 25" stroke="#888" stroke-dasharray="5 5"/>',
           '<text x="80" y="340" font-size="13">Predicted confidence in original grade</text>',
           '<text x="5" y="18" font-size="13">Observed correctness</text>']
    for tick in (0., .5, 1.):
        out.append(f'<text x="{55+270*tick:.1f}" y="315" font-size="12">{tick:.1f}</text>')
        out.append(f'<text x="23" y="{299-270*tick:.1f}" font-size="12">{tick:.1f}</text>')
    for index, (name, metrics) in enumerate(sorted(methods.items())):
        color = colors[index % len(colors)]
        bins = [b for b in metrics.get('original_grade_reliability', []) if b['n'] > 0]
        coordinates = [(55 + 270*b['mean_probability'], 295 - 270*b['observed_frequency']) for b in bins]
        pts = ' '.join(f'{x:.2f},{y:.2f}' for x, y in coordinates)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.5"/>')
        for (x, y), bucket in zip(coordinates, bins):
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="{color}"><title>n={bucket["n"]}</title></circle>')
        y = 45 + index*38
        out.append(f'<line x1="365" x2="390" y1="{y}" y2="{y}" stroke="{color}" stroke-width="3"/>')
        out.append(f'<text x="400" y="{y+5}" font-size="12">{html.escape(name)}</text>')
    return ''.join(out) + '</svg>'


def evaluation_html(result):
    """Readable frozen external comparison; never labels calibration as test."""
    out = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>TimeBase frozen external evaluation</title>',
           '<style>body{font:15px/1.6 system-ui,sans-serif;max-width:1200px;margin:30px auto;padding:0 20px;color:#17334a}table{border-collapse:collapse;width:100%;margin:16px 0}td,th{padding:8px;border-bottom:1px solid #dce5ec;text-align:left}th{background:#e9f2fa}svg{width:100%;max-width:1000px}h2{margin-top:40px}</style>',
           '<h1>TimeBase frozen external evaluation</h1>',
           '<p>Independent of CURRENT fitting and protected calibration. These cohorts have historical registrations and are not a newly untouched study-blind test. Results are separated by cohort and visit; repeated MrOS visits are not pooled as independent patients.</p>',
           f'<p>Records: {value(result.get("evaluated_records"))}; unique patients: {value(result.get("evaluated_unique_people"))}; repeated MrOS patients: {value(result.get("mros_cross_visit_people"))}.</p>']
    for cohort, data in sorted(result['cohorts'].items()):
        out += [f'<h2>{html.escape(cohort)}</h2><p>{html.escape(data["scope"])}</p>',
                '<h3>Original AHI and severity</h3><table><tr><th>Metric</th><th>Value</th></tr>']
        for key in ('reference_records', 'prediction_successes', 'prediction_failures', 'accuracy_with_failures',
                    'macro_f1_with_failures', 'mae_valid_predictions', 'bias_predicted_minus_reference'):
            out.append(f'<tr><td>{key}</td><td>{value(data["point"].get(key))}</td></tr>')
        out.append('</table><h3>Four-class probability comparison</h3><p>Brier, NLL and curves condition on valid predictions. Full-cohort failure and review denominators are retained in RESULT.json.</p><table><tr><th>Method</th><th>Brier</th><th>NLL</th><th>Original-grade ACC</th><th>Argmax ACC</th></tr>')
        for name, scores in sorted(data['probability'].items()):
            out.append('<tr><td>' + html.escape(name) + '</td>' + ''.join('<td>' + value(scores.get(key)) + '</td>'
                       for key in ('brier', 'nll', 'original_grade_accuracy', 'probability_argmax_accuracy')) + '</tr>')
        out.append('</table>' + reliability_svg(data['probability']))
        out.append('<h3>Standard and adaptive intervals</h3><table><tr><th>Method</th><th>Target</th><th>Coverage</th><th>Mean width</th><th>Automatic fraction</th><th>Error among automatic</th></tr>')
        for name, levels in data['intervals']['metrics'].items():
            for level, score in levels.items():
                out.append(f'<tr><td>{html.escape(name)}</td><td>{html.escape(level)}%</td>' + ''.join(
                    '<td>' + value(score.get(key)) + '</td>' for key in ('actual_coverage', 'mean_width', 'automatic_fraction',
                                                                      'grading_error_rate_among_automatic')) + '</tr>')
        out.append('</table><p>Automatic fractions above use the interval-only rule. Combined report review flags additionally consider class-probability disagreement. Class-specific coverage, fixed-review-budget metrics and full counts are in RESULT.json.</p>')
    return ''.join(out) + '</html>'

"""Score counts from the observed portions against the full released diagnostic TST."""
import json
from pathlib import Path
from statistics import mean


HERE = Path(__file__).resolve().parent


def grade(ahi):
    return sum(ahi >= threshold for threshold in (5, 15, 30))


def measure(rows, key):
    values = [3600 * row[key] / row['full_sleep_s'] for row in rows]
    errors = [value - row['reference'] for value, row in zip(values, rows)]
    correct = sum(grade(value) == row['reference_grade'] for value, row in zip(values, rows))
    return dict(n=len(rows), correct=correct, accuracy=correct / len(rows),
                mean_absolute_error_per_hour=mean(map(abs, errors)), mean_signed_error_per_hour=mean(errors))


def main():
    data = json.loads((HERE / 'v3_outputs.private.json').read_bytes())
    paired = [pair for pair in data.values() if pair['Pressure']['fixed'] and pair['Thermistor']['fixed']]
    assert len(paired) == 249
    for pair in paired:
        assert pair['Pressure']['full_sleep_s'] == pair['Thermistor']['full_sleep_s']
        for row in pair.values():
            assert row['auto_all'] is not None and row['manual'] is not None and row['full_sleep_s'] > 0
            assert abs(row['reference'] - row['full_events'] * 3600 / row['full_sleep_s']) < 1e-7
    out = dict(nights=len(paired), units='events/hr', reference='source full diagnostic events / full diagnostic TST',
               numerator_scope='previous frozen count, limited to QC-valid signal', denominator_scope='entire published diagnostic record manual TST',
               interpretation='Mismatched exposure sensitivity. Counts are not extrapolated over missing sleep.')
    for sensor in ('Pressure', 'Thermistor'):
        rows = [pair[sensor] for pair in paired]
        out[sensor] = {key: measure(rows, key) for key in ('auto_count', 'manual_count')}
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()

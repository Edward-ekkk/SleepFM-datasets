"""Collect atomic export receipts without re-reading source signals or outcomes."""
from collections import Counter
from datetime import datetime, timezone
import json
import export_short_rails as e

tasks = e.select('full')
expected = {row['record_id'] for row, _, _ in tasks}
completed, pending, counts = [], [], Counter()
exporter_sha = e.sha(e.HERE / 'export_short_rails.py')
for row, _, _ in tasks:
    rid = row['record_id']
    folder = e.HERE / 'private' / rid
    path = folder / 'receipt.json'
    if not path.exists():
        pending.append(rid)
        continue
    receipt = e.a.load(path)
    assert receipt['record_id'] == rid and receipt['status'] == 'pass'
    assert receipt['exporter_sha256'] == exporter_sha
    assert receipt['policy']['rail_duration_cutoff_seconds'] == 1.0
    assert receipt['policy']['physical_values_identical']
    assert receipt['policy']['old_valid_subset_of_alternative']
    completed.append(dict(record_id=rid, directory=str(folder), receipt_sha256=e.sha(path)))
    counts.update(receipt['counts'])
assert len(completed) + len(pending) == len(expected) == 249
out = dict(scope='fixed_roster_export_progress', fixed_roster_nights=249,
           completed_nights=len(completed), pending_nights=len(pending),
           is_complete_fixed_roster=len(completed) == 249, counts=dict(counts),
           completed_subset_is_not_population_weighted=True,
           contains_model_performance=False, exporter_sha256=exporter_sha,
           collected_utc=datetime.now(timezone.utc).isoformat())
e.write(e.HERE / 'progress_summary.json', out)
e.write(e.HERE / 'progress_ready.private.json', dict(scope='completed_exports_only', records=completed))
e.write(e.HERE / 'pending.private.json', dict(fixed_roster_nights=249, pending_record_ids=pending))
print(json.dumps({k: v for k, v in out.items() if k != 'counts'}, indent=2))

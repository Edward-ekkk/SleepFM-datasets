"""Non-identifying input I/O sizing for the fixed 249-night experiment."""
import json
from pathlib import Path
import export_short_rails as e

tasks = e.select('full')
segments = [f['bytes'] for _, reg, _ in tasks for f in reg['source_files'] if f['source_path'].lower().endswith('.edf')]
done = {p.parent.name for p in (e.HERE / 'private').glob('*/receipt.json')}
remaining = [f['bytes'] for row, reg, _ in tasks if row['record_id'] not in done for f in reg['source_files'] if f['source_path'].lower().endswith('.edf')]
out = dict(nights=len(tasks), completed_nights=len(done), segments=len(segments),
           original_edf_bytes=sum(segments), mean_segment_bytes=sum(segments)/len(segments),
           max_segment_bytes=max(segments), remaining_edf_bytes=sum(remaining),
           remaining_segments=len(remaining))
print(json.dumps(out, indent=2))

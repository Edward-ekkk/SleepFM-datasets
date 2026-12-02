"""Read-only publication guard against the latest admitted canonical records."""
import argparse,hashlib,json
from pathlib import Path
import sys
R=Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')
sys.path.insert(0,str(R/'scripts'))
from screen_event2000_public_all_cohorts import canonical
p=argparse.ArgumentParser();p.add_argument('batch');p.add_argument('snapshot');a=p.parse_args()
batch=R/'private_dedup'/a.batch;snapshot=R/a.snapshot
plan=json.loads((batch/'public_targets.json').read_text());required=json.loads(snapshot.read_text())
target={canonical(r['dataset_id'],r['record_id']) for r in plan['records']}
missing={canonical(r['dataset_id'],r['record_id']) for r in required['records']}-target
assert not missing, f'{len(missing)} previously admitted records not covered'
proof=dict(status='ALL_LATEST_ADMISSIONS_COVERED_BY_FROZEN_PUBLIC_SCREEN',batch=a.batch,
    required_record_count=required['record_count'],public_target_count=len(target),
    snapshot_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest(),
    public_targets_sha256=hashlib.sha256((batch/'public_targets.json').read_bytes()).hexdigest(),
    script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),missing_count=0)
print(json.dumps(proof))

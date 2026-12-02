"""Verify downloaded LFS payload bytes; rejects pointer-only checkouts."""
import argparse, collections, hashlib, json
from pathlib import Path

def verify(root):
    root=Path(root).resolve();manifest=root/'catalog/payloads.jsonl'
    rows=[json.loads(s) for s in manifest.read_text(encoding='utf-8').splitlines()]
    if not rows:raise ValueError('Empty payload manifest is not a verified release')
    paths=[r['path'] for r in rows]
    if len(paths)!=len(set(paths)):raise ValueError('Duplicate paths in payload manifest')
    checked={};failures=[]
    for row in rows:
        rel=Path(row['path']).relative_to('dataset');p=(root/rel).resolve();p.relative_to(root)
        if not p.exists():failures.append({'path':str(rel),'error':'missing'});continue
        if p.stat().st_size!=row['bytes']:
            pointer=p.read_bytes() if p.stat().st_size<1024 else b''
            failures.append({'path':str(rel),'error':'git_lfs_pull_required' if pointer.startswith(b'version https://git-lfs.github.com/spec/v1') else 'size_mismatch'});continue
        h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
        if h.hexdigest()!=row['sha256']:failures.append({'path':str(rel),'error':'sha256_mismatch'})
        checked[row['path']]=h.hexdigest()
    result={'manifest_files':len(rows),'checked_files':len(checked),'verified_unique_sha256':len(set(checked.values())),'failures':failures,'all_passed':not failures and len(checked)==len(rows)}
    print(json.dumps(result,ensure_ascii=False,indent=2));return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args()
    raise SystemExit(0 if verify(a.root)['all_passed'] else 1)

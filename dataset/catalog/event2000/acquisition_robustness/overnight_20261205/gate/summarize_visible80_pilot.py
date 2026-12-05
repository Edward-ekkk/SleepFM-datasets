"""Export only counts and digests of existing mask-aware overlap-screen receipts."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(base):
    read = lambda path: json.loads(path.read_bytes())
    controls = read(base / "controls.json")
    result = {}
    for scope in ("shhs", "related", "mesa_mros", "public"):
        directory = base / scope
        receipts = sorted((directory / "receipts").glob("*.json"))
        roles, sums, status = Counter(), Counter(), Counter()
        aggregate = hashlib.sha256()
        bounds = set()
        for f in receipts:
            item = read(f)
            status[item["status"]] += 1
            bounds.add(item["bound"])
            assert int(f.stem) == item["ordinal"]
            aggregate.update(f"{f.stem} {sha(f)}\n".encode())
            if item["status"] != "complete":
                continue
            roles[item["reference_role"]] += 1
            assert len(item["records"]) == 5
            for ds in item["records"]:
                for key in ("coarse", "single_review", "two_lead_gt995", "noncomparable"):
                    sums[key] += ds[key]
                sums["two_lead_repeated_same_offset_query_reference_pairs"] += int(ds["repeated_consistent_two_lead"])
        assert len(bounds) <= 1
        result[scope] = dict(reference_views=len(receipts), receipt_status=dict(status), reference_roles=dict(roles),
                             total_query_reference_pairs=5 * status["complete"], review_summary=dict(sums),
                             result_from_full_screen_exists=(directory/"result.json").is_file(),
                             bound_run_digests=sorted(bounds), source_receipt_fingerprint=aggregate.hexdigest())
    print(json.dumps(dict(status="MASK_AWARE_FULL_SCREEN_INCOMPLETE", fixed_query_nights=5, scopes=result,
                          controls_sha256=sha(base / "controls.json"), template_set_sha256=controls["template_set_sha256"],
                          conclusion="The pilot cannot establish absence of training overlap. The full 600-second screen remains separate. The five within-source expert-reference comparisons reuse one set of predictions per night.",
                          scope_description="Counts are numeric reference views actually read for the mask-aware pilot. Reference roles and patient identities are not inferred across sources."),
                     ensure_ascii=False, indent=2, allow_nan=False))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    run(p.parse_args().base)

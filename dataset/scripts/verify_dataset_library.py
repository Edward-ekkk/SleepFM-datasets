"""Verify source retention, local README links, counts and unchanged admission gates."""
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from build_dataset_library import ROOT, CAT, read, rows, dump, sha


def main():
    entries = rows(CAT / "catalog.jsonl")
    summary = read(CAT / "SUMMARY.json")
    mapping = read(CAT / "worklist_mapping.json")
    assert len(entries) == summary["source_cards_after_metadata_identity_grouping"]
    assert len({e["folder_id"] for e in entries}) == len(entries)
    references = Counter((r["path"], r["line"]) for e in entries for r in e["member_refs"] if r["line"] > 0)
    # Lexical normalization avoids thousands of slow Windows realpath calls;
    # every target must still exist as an actual local file.
    checked = set()
    for e in entries:
        path = ROOT / e["readme"]
        assert path.is_file(), path
        assert read(path.with_name("metadata.json"))["source_id"] == e["source_id"]
    pages = [ROOT / e["readme"] for e in entries]
    pages += list((ROOT / "partially_compatible/index").glob("*.md"))
    pages += [ROOT / "partially_compatible/README.md", ROOT / "fully_compatible/README.md", CAT / "POLICY.md", CAT / "WORKLIST.md", ROOT.parent / "README.md"]
    for path in pages:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf8")):
            if target.startswith(("http://", "https://", "#")):
                continue
            local = os.path.normpath(path.parent / target.split("#")[0])
            if local not in checked:
                assert Path(local).is_file(), (path, target)
                checked.add(local)
    for rel, expected in [("catalog/event2000/worklist.jsonl", 1762), ("catalog/discovery_source_index.jsonl", 2552)]:
        assert len(rows(ROOT / rel)) == expected
        assert all(references[(rel, n)] == 1 for n in range(1, expected + 1))
    for row in rows(ROOT / "catalog/event2000/worklist.jsonl"):
        assert row["collection_route"]["readme"] == mapping[row["work_id"]]
        assert (ROOT / mapping[row["work_id"]]).is_file()
    for path, expected in summary["source_hashes"].items():
        assert sha(ROOT / path) == expected, path
    assert sha(ROOT / "experiment_ready/training_ready_v2/admission.json") == summary["training_admission_sha256_unchanged"]
    assert read(ROOT / "experiment_ready/training_ready_v2/admission.json")["status"] == "HOLD_FINAL_VALIDATION_PENDING"
    assert sum(e["historical_quality_candidates"] for e in entries) == summary["historical_quality_candidates"] == 1108
    assert not list((ROOT / "fully_compatible").glob("*/README.md"))
    result = {"status": "PASS", "source_cards_checked": len(entries), "readme_pages_checked": len(pages), "unique_local_link_targets_checked": len(checked), "old_review_entries_retained_exactly_once": 1762, "old_discovery_entries_retained_exactly_once": 2552, "historical_quality_candidates_not_final_admissions": 1108, "full_folder_admissions": 0, "source_card_count_is_not_dataset_or_sample_count": True, "training_admission_sha256_unchanged": True, "raw_payload_verification_is_separate": True, "verification_scope": "Metadata retention, identities, counters, local links and unchanged admission; not new raw-waveform review, external URL recheck or global cohort dedup.", "publication_status": "NOT_CHECKED_BY_THIS_SCRIPT"}
    dump(CAT / "VERIFICATION.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

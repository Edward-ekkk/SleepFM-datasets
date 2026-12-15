"""Reconcile historical supervision volume by provisional review status."""
from collections import defaultdict
import csv
from io import StringIO
from pathlib import Path

HERE = Path(__file__).resolve().parent

def calculate():
    if not __debug__:
        raise ValueError("Enable assertions")
    groups = defaultdict(lambda: [0, 0, 0, 0])
    with (HERE/"progress.csv").open(encoding="utf8") as inp:
        rows = list(csv.DictReader(inp))
    assert len(rows) == 1108 and len({r["public_ordinal"] for r in rows}) == 1108
    for r in rows:
        state = r["review_state_including_completed_checks"]
        group = {"no_flag_in_original_pass": "provisionally_clear",
                 "alert": "pending_review", "gap": "pending_review",
                 "alert_and_gap": "pending_review",
                 "awaiting_review": "not_audited"}[state]
        n = int(r["supervised_windows"])
        positive = int(r["positive_windows"])
        sec = int(r["unique_supervised_target_seconds"])
        assert n >= 1440 and sec == 10*n and 0 <= positive <= n
        assert int(r["strict_admitted"]) == 0
        for source in (r["dataset_id"], "ALL"):
            for category in (group, "ALL"):
                key = (source, category)
                groups[key] = [a+b for a,b in zip(groups[key], (1, n, positive, sec))]
    output = StringIO()
    writer = csv.writer(output,lineterminator="\n")
    writer.writerow(["source","status","candidate_records","known_windows","positive_windows",
                     "supervised_seconds","supervised_hours","strict_records"])
    for key, (count, n, positive, sec) in sorted(groups.items()):
        writer.writerow([*key, count, n, positive, sec, f"{sec/3600:.3f}", 0])
    return output.getvalue()

if __name__ == "__main__":
    result = calculate()
    assert result == (HERE/"exposure.csv").read_text(encoding="utf8")
    print(result, end="")

"""Find open respiratory catalogue entries and identify changes since the previous check."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

SOURCE = "https://joshuabmoore.github.io/somnodex/data/datasets.json"


def summarize(data):
    catalogue = json.loads(data)
    datasets = catalogue["datasets"]
    ids = {row["id"] for row in datasets}
    if len(ids) != len(datasets) or len(ids) != catalogue["stats"]["n_datasets"]:
        raise ValueError("Catalogue totals or identifiers have changed unexpectedly")
    selected = {}
    for row in datasets:
        modalities = row["recording"]["modalities"]
        if row["access"] == "open" and "respiratory" in modalities:
            selected[row["id"]] = {
                "source_url": row["url"],
                "lists_spo2": "spo2" in modalities,
                "listed_events": (sorted(row["annotations"]["events"])
                                  if "events" in row["annotations"] else None),
                "display_name": row.get("short_name",row["name"]),
            }
    return {
        "source": SOURCE,
        "catalogue_generated_at": catalogue["generated_at"],
        "source_sha256": sha256(data).hexdigest(),
        "total": len(datasets),
        "by_access": dict(Counter(row["access"] for row in datasets)),
        "open_with_respiratory": selected,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-file", type=Path, help="Read an already downloaded catalogue")
    parser.add_argument("--compare", type=Path, help="Compare respiratory entries to a saved screen")
    args = parser.parse_args()
    if args.source_file:
        data = args.source_file.read_bytes()
    else:
        with urlopen(SOURCE, timeout=30) as response:
            data = response.read()
    summary = summarize(data)
    if args.compare:
        before = json.loads(args.compare.read_bytes())["open_with_respiratory"]
        after = summary["open_with_respiratory"]
        summary["changes"] = {
            "added": sorted(after.keys() - before.keys()),
            "removed": sorted(before.keys() - after.keys()),
            "updated": sorted(i for i in before.keys() & after.keys() if before[i] != after[i]),
        }
    args.output.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()

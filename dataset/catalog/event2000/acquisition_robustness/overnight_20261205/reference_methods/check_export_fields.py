"""Check if sensor-specific human references are identifiable in released native annotation tables."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile


def tag(e):
    return e.tag.split("}")[-1]


def india(raw):
    reports = Counter()
    families = Counter()
    details = Counter()
    for file in sorted(raw.glob("*.xlsx")):
        if not re.fullmatch(r"SN[0-9]+", file.stem):
            continue
        with ZipFile(file) as z:
            strings = []
            if "xl/sharedStrings.xml" in z.namelist():
                strings = ["".join(x.text or "" for x in row.iter() if tag(x) == "t")
                           for row in ET.fromstring(z.read("xl/sharedStrings.xml"))]
            book = ET.fromstring(z.read("xl/workbook.xml"))
            rel = {x.get("Id"): x.get("Target") for x in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
            titles = [x for x in book.iter() if tag(x) == "sheet"]
            for s in titles:
                if s.get("name", "").lower().startswith("flow"):
                    families[s.get("name")] += 1
            flow = [s for s in titles if s.get("name") == "Flow Events"]
            if not flow:
                reports["without_Flow_Events_sheet"] += 1
                continue
            assert len(flow) == 1
            target = rel[next(v for k,v in flow[0].attrib.items() if k.endswith("}id"))]
            path = target.lstrip("/") if target.startswith("/") else "xl/" + target
            sheet = ET.fromstring(z.read(path))
            header = []
            occupied = set()
            for row in sheet.iter():
                if tag(row) != "row" or int(row.get("r")) < 8:
                    continue
                for cell in row:
                    if tag(cell) != "c":
                        continue
                    val = next((x.text for x in cell if tag(x) == "v"), None)
                    if val is None:
                        continue
                    col = re.match("[A-Z]+", cell.get("r"))[0]
                    if int(row.get("r")) == 8:
                        header.append((col, strings[int(val)] if cell.get("t") == "s" else val))
                    else:
                        occupied.add(col)
            outcomes = {"Time start", "Time end", "Value", "Event name", "Sleep stage"}
            # Do not emit arbitrary worksheet cell contents.
            assert all(v in outcomes for _,v in header), "new or unexpected Flow Events headers require review"
            reports["with_Flow_Events_sheet"] += 1
            details[",".join(v for _,v in header) + " / " + ",".join(sorted(occupied))] += 1
    return {"workbooks": sum(reports.values()), "source_sheet_counts": reports,
            "flow_sheet_names": families, "released_column_names_and_populated_event_columns": details}


def athens(dataset, archive):
    attr_sets, parents, childtags, familytypes = Counter(), Counter(), Counter(), Counter()
    seen, file_references = set(), Counter()
    records = 0
    for path in sorted(dataset.glob("experiment_ready/event2000_psgaudio_b[0-9][0-9][0-9]/registry.jsonl")):
        for line in path.read_bytes().splitlines():
            row = json.loads(line)
            files = [f for f in row["source_files"] if f["source_path"].lower().endswith(".rml")]
            assert len(files) == 1
            [entry] = files
            assert "/APNEA_RML/" in entry["source_path"] and "clean" not in entry["source_path"].lower()
            records += 1
            file_references[row["references"][0]["reference"]] += 1
            if entry["sha256"] in seen:
                continue
            doc = (archive / (entry["official_md5"] + ".rml")).read_bytes()
            assert hashlib.sha256(doc).hexdigest() == entry["sha256"]
            seen.add(entry["sha256"])
            root = ET.fromstring(doc)
            for parent in root.iter():
                for elem in parent:
                    if tag(elem) != "Event" or elem.get("Family", "").casefold() != "respiratory":
                        continue
                    attr_sets[",".join(sorted(elem.attrib))] += 1
                    parents[tag(parent)] += 1
                    for ch in elem:
                        childtags[tag(ch)] += 1
                    # Only publish the prespecified technical event vocabulary.
                    label = elem.get("Type", "")
                    known = {"ObstructiveApnea","CentralApnea","MixedApnea","Hypopnea","RERA","PeriodicBreathing","CheyneStokesRespiration"}
                    familytypes[label if label in known else "other_respiratory_type"] += 1
    return {"registry_rows": records, "distinct_original_rml_sha256_count": len(seen),
            "original_reference_selections": file_references, "respiratory_event_element_attributes": attr_sets,
            "respiratory_event_parent_elements": parents, "respiratory_event_child_elements": childtags,
            "respiratory_event_types": familytypes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["india", "athens"])
    p.add_argument("--raw", type=Path, required=True)
    p.add_argument("--dataset-root", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = india(a.raw) if a.mode == "india" else athens(a.dataset_root, a.raw)
    a.out.write_bytes((json.dumps(result, indent=2, ensure_ascii=True) + "\n").encode())
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()

"""Summarize the publisher's ABED Source Data ZIP without exposing participant identifiers."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


def summarize(source):
    expected = "41bbb4d6295a643f7e4ccdf39721ee34dd1af58994dd6e0226d0ca3d5a9fadc9"
    contents = source.read_bytes()
    inner_name = "41467_2026_69163_MOESM4_ESM.zip"
    if hashlib.sha256(contents).hexdigest() != expected:
        with ZipFile(io.BytesIO(contents)) as bundle:
            nested = [
                name for name in bundle.namelist() if name.split("/")[-1] == inner_name
            ]
            if len(nested) != 1:
                raise ValueError("Publisher Source Data ZIP missing or ambiguous")
            contents = bundle.read(nested[0])
    if hashlib.sha256(contents).hexdigest() != expected:
        raise ValueError("Unrecognized Source Data ZIP")
    with ZipFile(io.BytesIO(contents)) as source_zip:
        data_files = [
            p
            for p in source_zip.namelist()
            if p.startswith("spreadsheets/")
            and not p.endswith("/")
            and not p.endswith(".DS_Store")
        ]
        if not all(f.lower().endswith(".csv") for f in data_files):
            raise ValueError("Unexpected data type in this release")

        def read(name):
            with source_zip.open("spreadsheets/" + name + ".csv") as f:
                return list(
                    csv.DictReader(
                        io.TextIOWrapper(f, encoding="utf-8-sig", newline="")
                    )
                )

        intervals = read("fig2a_1")
        pairs = read("Fig1e")
        if any(float(row["P_ahi"]) < 0 or float(row["T_ahi"]) < 0 for row in pairs):
            raise ValueError("Unexpected negative AHI")
        return dict(
            source_sha256=expected,
            source_zip_bytes=len(contents),
            csv_files=len(data_files),
            ahi_figure_rows=len(pairs),
            cohort_counts_in_table1=dict(Counter(r["cohort"] for r in read("table_1"))),
            figure2a_interval_rows=len(intervals),
            figure2a_distinct_record_keys=len({r["record"] for r in intervals}),
            figure2a_positive_duration_rows=sum(
                int(r["stop_sample"]) > int(r["start_sample"]) for r in intervals
            ),
            figure2c_probability_rows=len(read("Fig2c")),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_zip", type=Path)
    print(json.dumps(summarize(parser.parse_args().source_zip), indent=2))

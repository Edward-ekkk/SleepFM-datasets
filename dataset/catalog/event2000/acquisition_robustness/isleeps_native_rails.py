"""Read original iSLEEPS EDFs on the fixed evaluation roster, using the verified channel mapping."""

import argparse
import hashlib
import json
from pathlib import Path

import pyedflib

from native_rails import rail_runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("catalog", type=Path, help="dataset/catalog/records_isleeps_combined.jsonl")
    parser.add_argument("raw_edf_directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    roster = json.loads(args.manifest.read_bytes())["records"]
    with args.catalog.open(encoding="utf8") as stream:
        sources = {r["record_id"]: r for r in map(json.loads, stream)}
    observations = []
    for r in roster:
        if r["dataset_id"] != "isleeps_combined":
            continue
        source = sources[r["record_id"]]
        edf = args.raw_edf_directory / Path(source["source_edf"]).name
        with edf.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != source["source_edf_sha256"]:
            raise ValueError(f"EDF checksum mismatch for {edf.name}")
        channels = {}
        with pyedflib.EdfReader(str(edf)) as reader:
            for canonical, label in source["four_channel_mapping"].items():
                index = reader.getSignalLabels().index(label)
                hz = float(reader.getSampleFrequency(index))
                if hz != source["native_stored_channel_rates_hz"][canonical]:
                    raise ValueError(f"Sample rate changed for {edf.name} {label}")
                channel = {"label": label, "stored_Hz": hz}
                if canonical != "SpO2":
                    samples = reader.readSignal(index, digital=True)
                    lo, hi = int(reader.getDigitalMinimum(index)), int(reader.getDigitalMaximum(index))
                    channel.update(low=rail_runs(samples, lo, hz), high=rail_runs(samples, hi, hz))
                channels[canonical] = channel
        observations.append({"record_key":r["record_key"], "source_edf_sha256":digest,
                             "source_url":source["source_urls"][0], "channels":channels})
    args.output.write_text(json.dumps({"scope":"Whole native respiratory traces. Sustained rail >=1 second. Selected thermal flow channel. Source QC may have used other rules.", "records":observations}, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()

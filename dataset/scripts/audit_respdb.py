"""Inspect native time, displacement, beam state, splits and byte duplicates in RespDB."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import pickletools
from pathlib import Path
import statistics
import struct

import numpy as np

from respdb_rpm_reader import open_readonly, decode_signal


REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "dataset/catalog/two_tier/round033"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inspect(signal_id, raw, modality, authored_corrupt, length):
    frame = decode_signal(raw)
    t, y, beam = frame["time"], frame["amplitude"], frame["beam_on"]
    # Check independent scalar reads in all three physical rows of the native block.
    block = next(value for op,value,_ in pickletools.genops(raw) if op.name == "BINBYTES" and len(value)>8)
    for column, array in enumerate((y,t,beam)):
        for i in (0,len(t)//2,len(t)-1):
            expected_bits, = struct.unpack_from('<Q',block,8*(column*len(t)+i))
            assert expected_bits == array.view('<u8')[i]
    delta = np.diff(t)
    valid_step = delta[(delta > 0) & np.isfinite(delta)]
    dt = float(np.median(valid_step)) if len(valid_step) else None
    finite_y = y[np.isfinite(y)]
    measured_duration = float(t[-1]-t[0]) if np.isfinite(t[[0,-1]]).all() else None
    beam_values = [float(x) for x in np.unique(beam[np.isfinite(beam)])]
    metrics = {"id": signal_id, "modality": modality, "author_flag_is_corrupted": bool(authored_corrupt),
               "samples": len(t), "native_duration_seconds": measured_duration, "database_length_secs": length,
               "median_positive_delta_seconds": dt, "nonpositive_time_deltas": int((delta <= 0).sum()),
               "repeated_timestamps": int((delta == 0).sum()), "reversed_time_steps": int((delta < 0).sum()),
               "time_steps_over_1_5x_median": int((delta > 1.5*dt).sum()) if dt else None,
               "nonfinite_times": int((~np.isfinite(t)).sum()), "nonfinite_amplitudes": int((~np.isfinite(y)).sum()),
               "nonfinite_beam_states": int((~np.isfinite(beam)).sum()), "beam_states": beam_values,
               "distinct_finite_amplitudes": len(np.unique(finite_y)), "index_present": "source_index" in frame}
    canonical = hashlib.sha256()
    for arr in (t,y,beam):
        canonical.update(arr.tobytes(order="C"))
    return metrics, canonical.hexdigest(), sha(y.tobytes(order="C"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    raw_identity = next(item for item in json.loads((REPO/"dataset/catalog/two_tier/round029/RESPDB_file_bucket.json").read_text("utf8"))["contents"] if item["key"] == args.database.name)
    assert args.database.stat().st_size == raw_identity["size"]
    with args.database.open("rb") as f:
        assert "md5:" + hashlib.file_digest(f, "md5").hexdigest() == raw_identity["checksum"]
    with args.database.open("rb") as f:
        db_sha = hashlib.file_digest(f, "sha256").hexdigest()
    with closing(open_readonly(args.database)) as db:
        integrity = db.execute("PRAGMA integrity_check").fetchall()
        assert integrity == [("ok",)]
        join = " FROM signal AS s JOIN researchnumber AS r ON r.id=s.research_number_id JOIN patient AS p ON p.id=r.patient_id "
        roster = db.execute('SELECT s.id, s.modality, s.is_corrupted, p.id, s.length_secs, s.hash'+join+'ORDER BY s.id')
        splitrows = db.execute('SELECT project, "set", signal_id FROM deeplearningdataset').fetchall()
        splits = defaultdict(list)
        for project, split, sid in splitrows:
            splits[sid].append((project, split))
        raw_hashes, amplitude_hashes, native_hashes, authors = (defaultdict(list) for _ in range(4))
        all_people, excluded_people, included_people = set(), set(), set()
        flagged_people, filtered_people = set(), set()
        filtered_splits, filtered_split_people = Counter(), defaultdict(set)
        split_counts, splits_per_person = Counter(), defaultdict(set)
        split_people, modalities = defaultdict(set), defaultdict(list)
        absent_ids, unknown_flag_ids, rows = [], [], []
        for sid, modality, corrupt, person, length, author_hash in roster:
            blob, = db.execute('SELECT df_signal FROM signal WHERE id=?', (sid,)).fetchone()
            metrics, canonical, amp_hash = inspect(sid, blob, modality, corrupt, length)
            raw_hashes[sha(blob)].append(sid)
            native_hashes[canonical].append(sid)
            amplitude_hashes[amp_hash].append(sid)
            authors[author_hash].append(sid)
            all_people.add(person)
            if corrupt: flagged_people.add(person)
            if not splits[sid]:
                absent_ids.append(sid)
                excluded_people.add(person)
            if bool(corrupt) != (not splits[sid]):
                unknown_flag_ids.append(sid)
            for project, split in splits[sid]:
                included_people.add(person)
                split_counts[(project,split)] += 1
                splits_per_person[(project,person)].add(split)
                split_people[(project,split)].add(person)
                if not corrupt:
                    filtered_people.add(person)
                    filtered_splits[(project,split)] += 1
                    filtered_split_people[(project,split)].add(person)
            metrics["split"] = [dict(project=p,split=s) for p,s in splits[sid]]
            rows.append(metrics)
            modalities[modality].append(metrics)
        def repeated(groups):
            return [v for v in groups.values() if len(v)>1]
        assert len(rows) == db.execute('SELECT count(*) FROM signal').fetchone()[0]
        assert len(all_people) == db.execute('SELECT count(*) FROM patient').fetchone()[0]
        audit = {"database_sha256": db_sha, "official_md5": raw_identity["checksum"], "bytes": args.database.stat().st_size,
                 "sqlite_integrity_check": "ok", "signal_rows_read_full":len(rows), "distinct_patient_ids": len(all_people),
                 "total_native_samples": sum(r["samples"] for r in rows),
                 "scalar_bit_checks_against_original_buffer":9 * len(rows),
                 "modality": {m: {"signals":len(rr),"samples":sum(r["samples"] for r in rr),
                                  "records_with_nonpositive_time_step":sum(r["nonpositive_time_deltas"]>0 for r in rr),
                                  "records_with_repeated_timestamp":sum(r["repeated_timestamps"]>0 for r in rr),
                                  "records_with_reversed_step":sum(r["reversed_time_steps"]>0 for r in rr),
                                  "records_with_any_nonfinite_time_displacement_or_beam_state":sum(bool(r["nonfinite_times"] or r["nonfinite_amplitudes"] or r["nonfinite_beam_states"]) for r in rr),
                                  "effective_hz_from_each_record_median_positive_step_rounded_3dp":dict(Counter(round(1/r["median_positive_delta_seconds"],3) for r in rr if r["median_positive_delta_seconds"])),
                                  "median_of_record_median_positive_steps_seconds": statistics.median(r["median_positive_delta_seconds"] for r in rr if r["median_positive_delta_seconds"]),
                                  "records_with_step_over_1_5x_median":sum(bool(r["time_steps_over_1_5x_median"]) for r in rr),
                                  "native_endpoint_duration_sum_seconds":sum(r["native_duration_seconds"] or 0 for r in rr)} for m,rr in modalities.items()},
                 "split_memberships":len(splitrows),"distinct_assigned_patient_ids":len(included_people),
                 "split_counts":[{"project":p,"split":s,"records":n,"patient_ids":len(split_people[(p,s)])}
                                 for (p,s),n in sorted(split_counts.items())],
                 "author_client_filtered_splits":[{"project":p,"split":s,"records":n,"patient_ids":len(filtered_split_people[(p,s)])}
                                                 for (p,s),n in sorted(filtered_splits.items())],
                 "author_client_filtered_total":sum(filtered_splits.values()),
                 "author_client_filtered_distinct_patient_ids":len(filtered_people),
                 "author_flagged_distinct_patient_ids":len(flagged_people),
                 "author_flagged_patient_ids_also_present_in_filtered_splits":len(flagged_people & filtered_people),
                 "publication_readme_comparison": {
                     "reference":"dataset/partially_compatible/DC-2cab17f231dd/documentation/source_README.md",
                     "readme_total_signals_patients":[2510,419], "readme_flagged_signals_patients":[8,3],
                     "readme_client_filtered_signals_patients":[2502,416],
                     "native_cadence_caution":"README specifies CBCT 66 Hz. All stored CBCT series have approximately 15 Hz from measured timestamp spacing. Original hardware rate, any prior reduction and cause are unverified."},
                 "patient_ids_shared_across_splits_per_project":sum(len(s)>1 for s in splits_per_person.values()),
                 "n_excluded_patient_ids":len(excluded_people),"excluded_also_included_patient_ids":len(excluded_people & included_people),
                 "signals_missing_author_split":absent_ids,"source_flag_differs_from_split_exclusion":unknown_flag_ids,
                 "records_flagged_corrupted_by_author":[r for r in rows if r["author_flag_is_corrupted"]],
                 "duplicate_serialized_blob_groups":repeated(raw_hashes),"duplicate_native_time_amplitude_beam_groups":repeated(native_hashes),
                 "duplicate_native_amplitude_groups":repeated(amplitude_hashes),"duplicate_author_hash_groups":repeated(authors),
                 "corruption_reason_per_record":"No cause column in signal. Native clock, nonfinite values, amplitude variation and beam states describe the observed signal only.",
                 "clinical_scope":"Anteroposterior chest wall motion during radiation treatment, with beam state. Manual sleep respiratory events and four TimeBase PSG channels unavailable.",
                 "time_processing":"Native time and sample values used before beam cropping, interpolation or baseline adjustment.",
                 "dedup_scope":"Intra-database exact native arrays and author split membership. Partial waveform overlap or patient overlap with external cohorts is untested.",
                 "client_schema_reference":{"repository":"IPMI-ICNS-UKE/respiratory-signal-database","resp_db/client.py":"d0eca2f3300b2c5ca93aeac40e0de739b94676a1",
                                            "resp_db/sql.py":"6f4b8c7588594e51e90f8f4d2d561f96d1ed7f9c"}}
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"RESPDB_native_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")
    with (args.out/"RESPDB_record_metrics.jsonl").open("w",encoding="utf8") as f:
        for row in rows: f.write(json.dumps(row,allow_nan=False)+"\n")
    print(json.dumps({k:audit[k] for k in ["signal_rows_read_full","distinct_patient_ids","total_native_samples","split_memberships","signals_missing_author_split"]}))


if __name__ == "__main__":
    main()

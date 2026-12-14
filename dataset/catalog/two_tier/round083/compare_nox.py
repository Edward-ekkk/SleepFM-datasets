"""Join teaching folders on their complete four-channel binary identities and compare the earlier archive index."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

KEYS=("nasal pressure.ndf","thorax.ndf","abdomen.ndf","spo2.ndf")


def compare(legacy,previous):
    old={(c["size"],c["crc32"]) for p in previous for c in p["channels"]}
    old_rows=sum(len(p["channels"]) for p in previous)
    files=defaultdict(list); matched=[];totals=[];dbs=[]
    for r in legacy["records"]:
        if "native_leads" not in r:continue
        leads=r["native_leads"];key=tuple(leads[n]["sha256"] for n in KEYS);db=r["scoring_db"]
        m=db["tables"].get("scoring_marker",{})
        info=dict(label=r["label"],formal_manual_rows=m.get("positive_respiratory_rows",{}).get("manual",0),
                  distinct_manual_axis_count=m.get("distinct_positive_manual_type_start_end",0),
                  manual_interval_multiset_sha256=m.get("manual_interval_multiset_sha256"))
        files[key].append(info);dbs.append(db["bytes"])
        for n,c in leads.items():
            totals.append(c["bytes"])
            if (c["bytes"],c["crc32"]) in old:matched.append([r["label"],n])
    groups=list(files.values())
    return dict(provider_folders=len(legacy["records"]),adult_folders=len(dbs),
                complete_signal_file_reads=len(totals),complete_signal_bytes=sum(totals),
                complete_score_db_reads=len(dbs),complete_score_db_bytes=sum(dbs),
                distinct_complete_native_quartet_identities=len(groups),
                distinct_quartet_groups_with_formal_manual_intervals=sum(any(x["formal_manual_rows"] for x in g) for g in groups),
                groups=groups,prior_9_archive_channel_index_rows=old_rows,prior_unique_size_crc_pairs=len(old),
                matching_complete_files_by_size_crc32=matched,strict_independent_adult_nights_added=0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("legacy_receipt",type=Path);p.add_argument("earlier_archive_index",type=Path)
    a=p.parse_args();print(json.dumps(compare(json.loads(a.legacy_receipt.read_bytes()),json.loads(a.earlier_archive_index.read_bytes())),indent=2))

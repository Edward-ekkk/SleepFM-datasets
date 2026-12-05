"""Integrate checked edge cases once the original fixed-roster preparation has finished."""
import argparse
import json
from pathlib import Path
from prepare_pairs import digest,put

def main():
    p=argparse.ArgumentParser();p.add_argument("--prepared",required=True,type=Path);p.add_argument("--roster",required=True,type=Path)
    a=p.parse_args();records=json.loads(a.roster.read_bytes())["records"];target=a.prepared/"receipts"
    primary={s.stem for s in target.glob("*.json")};assert primary=={r["record_id"] for r in records},"primary preparation not complete"
    edges={r["record_id"] for r in records if r["registered_flow"]=="Thermistor" or "timeline_gaps" in r["source_reference"]}
    assert len(edges)==5;out=[]
    for rid in sorted(edges):
        new=a.prepared/"edge_receipts"/(rid+".json");assert new.is_file()
        edge=json.loads(new.read_bytes());assert edge["record_id"]==rid and edge["binding"]["roster_sha256"]==digest(a.roster)
        assert edge["status"] in {"NO_COMMON_KNOWN_CENTERS","PAIR_READY"} and edge["pair"]["full_same_clock_verified"]
        path=target/(rid+".json");old=json.loads(path.read_bytes());bak=a.prepared/"original_edge_holds"/path.name
        bak.parent.mkdir(exist_ok=True)
        if not bak.exists():
            assert old["status"]=="HOLD";bak.write_bytes(path.read_bytes())
        if path.read_bytes()!=new.read_bytes():put(path,edge)
        assert json.loads(path.read_bytes())==edge
        out.append({"record_id":rid,"old_sha256":digest(bak),"resolved_sha256":digest(path),"status":edge["status"]})
    put(a.prepared/"edge_resolutions.json",{"records":out});print("Recovered all five special records.")
if __name__=="__main__":main()

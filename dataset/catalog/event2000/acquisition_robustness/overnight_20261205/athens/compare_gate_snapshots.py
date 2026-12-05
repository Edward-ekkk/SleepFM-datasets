"""Audit a private score against the current frozen person/night training screen."""
import argparse
import hashlib
import json
from pathlib import Path

def digest(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gate",type=Path,required=True);p.add_argument("--scored",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    data=a.gate.read_bytes();g=json.loads(data);rows={r["record_id"]:r for r in g["records"]}
    checked=[]
    for f in sorted((a.scored/"receipts").glob("*.json")):
        raw=f.read_bytes();s=json.loads(raw);r=rows[s["record_id"]]
        assert r["release_for_frozen_inference"] and r["fitted_nights_screened"]==6173 and r["additional_visits_of_training_people_screened"]==122
        assert s["source_signal_sha256"]==r["source_signal_sha256"] and s["source_plan_sha256"]==r["plan_sha256"] and r["fitted_and_extra_unresolved_waveform_alerts"]==0
        checked.append({"record_id":s["record_id"],"score_receipt_sha256":digest(raw),
                        "matching_gate_row_sha256":digest(json.dumps(r,sort_keys=True,separators=(",",":")).encode())})
    a.output.write_text(json.dumps({"gate_snapshot_sha256":digest(data),"checked_records":len(checked),"records":checked},indent=2)+"\n")
if __name__=="__main__":main()

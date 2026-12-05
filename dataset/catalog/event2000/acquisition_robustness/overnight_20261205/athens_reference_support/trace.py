"""Query the deposited-data links and original record of two sensor-methods papers."""
import json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"recheck"))
from trace_deposits import lookup,datasets
if __name__=="__main__":
    terms=["EXT_ID:11236356","EXT_ID:28931660"]
    with ThreadPoolExecutor(2) as pool:papers=list(pool.map(lookup,terms))
    for p in papers:
        p["dataset_title_lookup"]=datasets('titles.title:"'+p["title"].strip("[] .")+'"')
    (HERE/"deposit_trace.json").write_bytes((json.dumps(papers,indent=2,ensure_ascii=False)+"\n").encode())
    for p in papers:print(p["doi"],p["datacite_related_datasets"]["count"],p["dataset_title_lookup"]["count"],p["labelled_supplements"])
